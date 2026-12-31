import json
import re
from graphlib import TopologicalSorter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
registries = {p.stem: json.loads(p.read_text()) for p in (root / "registry").glob("*.json")}
records = {}
for rows in registries.values():
    for row in rows:
        key = row["id"]
        if key in records:
            raise ValueError(f"Duplicate {key}")
        records[key] = row

features = {f["id"]: f for f in registries["features"]}
if set(features) != {f"FG-{i:02}" for i in range(1, 40)}:
    raise ValueError("Incomplete feature set")
state_machines_by_feature = {}
for state_machine in registries["state-machines"]:
    state_machines_by_feature.setdefault(state_machine["feature"], set()).add(state_machine["id"])
for feature_id, feature in features.items():
    registered = feature.get("state_machines", [])
    if len(registered) != len(set(registered)) or set(registered) != state_machines_by_feature.get(feature_id, set()):
        raise ValueError(f"{feature_id} state machine index is incomplete or stale")
for state_machine in registries["state-machines"]:
    if state_machine.get("feature") not in features:
        raise ValueError(f"{state_machine['id']} has an unknown feature")

capabilities = registries["capabilities"]
capability_kinds = {"capability", "state", "guardrail"}
capability_scopes = {"CORE", "EXTENDED", "ADVANCED", "EXPERIMENTAL", "EXTERNAL_DEPENDENCY", "DEFERRED", "BLOCKED"}
releases = {"R1", "R2", "R3", "R4"}
release_scopes = {
    "R1": {"CORE", "EXTERNAL_DEPENDENCY"},
    "R2": {"EXTENDED", "EXTERNAL_DEPENDENCY"},
    "R3": {"ADVANCED", "EXTERNAL_DEPENDENCY"},
    "R4": {"EXPERIMENTAL", "EXTERNAL_DEPENDENCY"},
}
external_providers = {"Accounting providers", "Email", "Payment providers", "POS providers", "Shopee", "Social media", "Spreadsheet platforms", "TikTok Shop", "Tokopedia ecosystem", "WhatsApp Business"}
capability_ids = {row["id"] for row in capabilities}
for row in records.values():
    retired = row.get("lifecycle") == "RETIRED"
    if row.get("feature", row["id"]) == "FG-33" and not retired:
        raise ValueError(f"{row['id']} missing retirement")
    for field in ("priority", "scope", "release", "specification_status"):
        if field in row and (row[field] == "RETIRED") != retired:
            raise ValueError(f"{row['id']} inconsistent {field}")
    if retired and any(row.get(field) for field in ("hard", "contracts", "hard_dependencies", "contract_dependencies", "requires_tasks")):
        raise ValueError(f"{row['id']} has active dependencies")
for capability in capabilities:
    feature = features.get(capability.get("feature"))
    if feature is None:
        raise ValueError(f"{capability['id']} has unknown feature")
    if capability.get("kind") not in capability_kinds:
        raise ValueError(f"{capability['id']} has invalid kind")
    if capability.get("lifecycle") != "RETIRED" and (capability.get("scope") not in capability_scopes or capability.get("release") not in releases):
        raise ValueError(f"{capability['id']} has invalid scope or release")
    if capability.get("lifecycle") != "RETIRED" and capability["scope"] not in release_scopes[capability["release"]]:
        raise ValueError(f"{capability['id']} release and scope do not match")
    if capability["name"] in external_providers and capability["scope"] != "EXTERNAL_DEPENDENCY":
        raise ValueError(f"{capability['id']} provider is not marked as an external dependency")
    for field, registry in (("flow", "user-flows"), ("story", "user-stories"), ("requirement", "requirements")):
        target = records.get(capability.get(field))
        if target is None or target.get("feature") != capability["feature"]:
            raise ValueError(f"{capability['id']} has invalid {field}")
    flow = records[capability["flow"]]
    story = records[capability["story"]]
    requirement = records[capability["requirement"]]
    if story.get("flow") != flow["id"] or requirement.get("story") != story["id"]:
        raise ValueError(f"{capability['id']} flow/story/requirement mapping is inconsistent")
    if capability["id"] not in feature["capabilities"]:
        raise ValueError(f"{capability['id']} missing from feature")
    if capability["scope"] == "CORE" and not capability.get("acceptance", "").strip():
        raise ValueError(f"{capability['id']} has no acceptance")
    if capability["scope"] == "CORE" and capability["name"].lower() not in capability["acceptance"].lower():
        if capability["kind"] != "state":
            raise ValueError(f"{capability['id']} acceptance does not cover its label")
    if capability["kind"] == "state":
        machine = records.get(capability.get("state_machine"))
        if machine is None or machine.get("feature") != capability["feature"]:
            raise ValueError(f"{capability['id']} has invalid state machine")
    elif capability.get("state_machine") is not None:
        raise ValueError(f"{capability['id']} has state machine without state kind")

statuses = {
    "specification_status": "NOT_STARTED ANALYZING DRAFT SPECIFIED REVIEWED",
    "implementation_status": "NOT_STARTED READY IN_PROGRESS IN_REVIEW CHANGES_REQUESTED VERIFIED MERGED RELEASED BLOCKED DEFERRED",
    "database_status": "NOT_REQUIRED PLANNED DESIGNED MIGRATED VERIFIED BLOCKED",
    "testing_status": "NOT_PLANNED PLANNED SPECIFIED IMPLEMENTED PASSING FAILING BLOCKED",
}
for row in records.values():
    if "feature" in row and row["feature"] not in features:
        raise ValueError(row["id"])
    for field in ("story", "flow", "rule", "state", "api", "event", "task", "capability"):
        value = row.get(field, "")
        if re.fullmatch(r"[A-Z]+-[A-Z]+-\d+", value) and value not in records:
            raise ValueError(value)

tables = {t["name"]: t["owner"] for t in registries["database-tables"]}
if not all(tables.values()):
    raise ValueError("Missing database owner")
coverage = {
    tuple(cell.strip() for cell in line.strip("|").split("|"))
    for line in (root / "06-database/TABLE-COVERAGE.md").read_text().splitlines()
    if line.startswith("|")
}
dictionary = set((root / "06-database/DATA-DICTIONARY.md").read_text().splitlines())
for table in registries["database-tables"]:
    row = tuple(table[field] for field in ("name", "owner", "feature", "status"))
    if row not in coverage:
        raise ValueError(f"{table['id']} missing or inconsistent table coverage")
    physical = table["status"] in {"CREATE_NOW", "REUSE_EXISTING"}
    if physical and "## " + table["name"] not in dictionary:
        raise ValueError(f"{table['id']} missing from data dictionary")

for registry, field in (
    ("user-stories", "stories"),
    ("implementation-tasks", "tasks"),
    ("test-cases", "test_cases"),
):
    indexed = [ref for feature in features.values() for ref in feature[field]]
    if sorted(indexed) != sorted(row["id"] for row in registries[registry]):
        raise ValueError(f"Incomplete or duplicate {registry} index")
story_tasks = {story["task"] for story in registries["user-stories"]}
tests_by_task = {}
for case in registries["test-cases"]:
    tests_by_task.setdefault(case["task"], set()).add(case["id"])
for task in registries["implementation-tasks"]:
    if task["id"] not in story_tasks:
        raise ValueError(f"{task['id']} has no story")
    if not task.get("owner", "").strip():
        raise ValueError(f"{task['id']} missing owner")
    assigned = tests_by_task.get(task["id"])
    if not assigned or assigned != set(task["tests"]):
        raise ValueError(f"{task['id']} inconsistent test assignments")
for story in registries["user-stories"]:
    if not story.get("owner", "").strip() or set(story["tests"]) != tests_by_task.get(story["task"]):
        raise ValueError(f"{story['id']} missing owner or inconsistent task tests")

for registry, file in (("user-stories", "JOBS-TO-BE-DONE"), ("requirements", "PRODUCT-REQUIREMENTS")):
    product = (root / "01-product" / (file + ".md")).read_text()
    for item in registries[registry]:
        if product.count("**" + item["id"] + "**") != 1:
            raise ValueError(f"{file} missing or duplicated {item['id']}")
        if item.get("lifecycle") == "RETIRED" and f"- **{item['id']}**" in product.split("## Arsip")[0]:
            raise ValueError(f"{item['id']} published as active in {file}")

pages_by_flow = {}
for page in registries["pages"]:
    flow = records.get(page.get("flow"))
    if flow is None or flow.get("feature") != page.get("feature"):
        raise ValueError(f"{page['id']} has invalid flow")
    if page.get("route") != flow.get("route"):
        raise ValueError(f"{page['id']} route does not match {page['flow']}")
    if page["flow"] in pages_by_flow:
        raise ValueError(f"Multiple page records for {page['flow']}")
    pages_by_flow[page["flow"]] = page
graph = TopologicalSorter()
for key, feature in features.items():
    if any(features.get(ref, {}).get("lifecycle") == "RETIRED" for ref in feature["dependencies"]):
        raise ValueError(f"{key} retired prerequisite")
    graph.add(key, *feature["dependencies"])
    for field, allowed in statuses.items():
        if feature[field] not in allowed.split() and not (field == "specification_status" and feature.get("lifecycle") == "RETIRED" and feature[field] == "RETIRED"):
            raise ValueError(f"{key} {field}")
    for field in ("dependencies", "user_flows", "business_rules", "bdd_scenarios", "test_cases", "tasks", "api_contracts"):
        if not feature[field] and field != "dependencies":
            raise ValueError(f"{key} {field}")
        for ref in feature[field]:
            if ref not in records or records[ref].get("feature", ref) != (ref if field == "dependencies" else key):
                raise ValueError(f"{key} {ref}")
    for capability in feature.get("capabilities", []):
        if capability not in capability_ids or records[capability].get("feature") != key:
            raise ValueError(f"{key} {capability}")
    for story in feature.get("stories", []):
        record = records.get(story)
        if record is None or record.get("feature") != key:
            raise ValueError(f"{key} {story}")
        if not record.get("acceptance", "").strip() or not record.get("tests"):
            raise ValueError(f"{story} lacks acceptance or tests")
        task = records.get(record.get("task"))
        if task is None or task.get("feature") != key or task.get("branch") != record.get("branch"):
            raise ValueError(f"{story} task/branch mismatch")
    for name in feature["database_entities"]:
        if name not in tables:
            raise ValueError(name)
    data_model = (root / next(path for path in feature["documents"] if path.endswith("/DATA-MODEL.md"))).read_text()
    for name in feature["database_entities"]:
        if name not in data_model:
            raise ValueError(f"{key} data model omits {name}")
    for path in feature["documents"]:
        if not (root / path).is_file():
            raise FileNotFoundError(path)
    if not any(p.endswith("/IMPLEMENTATION-PLAN.md") for p in feature["documents"]):
        raise ValueError(key)
    for task in feature["tasks"]:
        if not records[task]["branch"] or records[task]["branch"] not in feature["future_branches"]:
            raise ValueError(task)
        if records[task].get("plan") not in feature["documents"]:
            raise ValueError(f"{task} plan missing from feature documents")
    for scenario in feature["bdd_scenarios"]:
        case = records[scenario]
        source = (root / case["file"]).read_text()
        if case.get("feature") != key or case.get("flow") not in feature["user_flows"]:
            raise ValueError(f"{scenario} has invalid feature or flow")
        if "@" + scenario not in source or "@" + case["flow"] not in source or not set(case["tests"]) <= set(feature["test_cases"]):
            raise ValueError(scenario)
        if not case.get("expected", "").strip():
            raise ValueError(f"{scenario} has no observable expectation")
        scenario_start = source.index("@" + scenario)
        scenario_end = source.find("\n  @BDD-", scenario_start + len(scenario) + 1)
        scenario_source = source[scenario_start:] if scenario_end == -1 else source[scenario_start:scenario_end]
        if not re.search(r"^Feature:\s+.+$", source, re.MULTILINE):
            raise ValueError(f"{scenario} has no English Feature keyword")
        if not all(re.search(rf"^\s*{keyword}\s+", scenario_source, re.MULTILINE) for keyword in ("Given", "When", "Then")):
            raise ValueError(f"{scenario} is missing an English Gherkin step")
        if "@" + case["feature"] not in source:
            raise ValueError(f"{scenario} is missing its feature tag")
        expected = re.escape(case["expected"].strip().strip("`"))
        then_steps = " ".join(re.findall(r"^\s*Then\s+(.+)$", scenario_source, re.MULTILINE))
        if not re.search(expected, then_steps, re.IGNORECASE):
            raise ValueError(f"{scenario} expectation does not match a Then step")
        scenario_tags = re.findall(r"@[A-Za-z0-9_-]+", scenario_source.split("Scenario:", 1)[0])
        required_tags = {"@RETIRED", "@archive"} if feature.get("lifecycle") == "RETIRED" else {"@R1", "@" + feature["priority"]}
        if not required_tags.issubset(scenario_tags):
            raise ValueError(f"{scenario} is missing release or priority tags")
    for flow in feature["user_flows"]:
        page = pages_by_flow.get(flow)
        if page is None:
            raise ValueError(f"{flow} has no page mapping")
        if not any("@" + flow in (root / records[s]["file"]).read_text() for s in feature["bdd_scenarios"]):
            raise ValueError(flow)
    contracts = (root / next(path for path in feature["documents"] if path.endswith("/CONTRACTS.md"))).read_text()
    test_plan = (root / next(path for path in feature["documents"] if path.endswith("/TEST-PLAN.md"))).read_text()
    flow_doc = (root / next(path for path in feature["documents"] if path.endswith("/USER-FLOWS.md"))).read_text()
    rule_doc = (root / next(path for path in feature["documents"] if path.endswith("/BUSINESS-RULES.md"))).read_text()
    acceptance_doc = (root / next(path for path in feature["documents"] if path.endswith("/ACCEPTANCE-CRITERIA.md"))).read_text()
    for flow in feature["user_flows"]:
        if flow not in flow_doc:
            raise ValueError(f"{key} flow document omits {flow}")
    for rule in feature["business_rules"]:
        if rule not in rule_doc:
            raise ValueError(f"{key} business rules omit {rule}")
    for requirement in (row for row in registries["requirements"] if row.get("feature") == key):
        if requirement["id"] not in acceptance_doc:
            raise ValueError(f"{key} acceptance criteria omit {requirement['id']}")
    for api_id in feature["api_contracts"]:
        if api_id not in contracts:
            raise ValueError(f"{key} contract document omits {api_id}")
    for test_id in feature["test_cases"]:
        if test_id not in test_plan:
            raise ValueError(f"{key} test plan omits {test_id}")
    for event in (row for row in registries["events"] if row.get("feature") == key):
        if event["id"] not in contracts or event["event"] not in contracts:
            raise ValueError(f"{key} contract document omits event {event['id']}")
tuple(graph.static_order())

dependencies = {row["feature"]: row for row in registries["dependencies"]}
for key, feature in features.items():
    row = dependencies[key]
    if set(row["hard"]) != set(feature["dependencies"]):
        raise ValueError(f"{key} hard dependency mismatch")
    for contract in row.get("contracts", []):
        if contract["feature"] not in features or features[contract["feature"]].get("lifecycle") == "RETIRED" or not contract.get("contract") or not contract.get("required_fields"):
            raise ValueError(f"{key} malformed contract dependency")
        if contract["feature"] in row["hard"]:
            raise ValueError(f"{key} contract-only dependency is also hard")
for flow in registries["user-flows"]:
    if flow["id"] not in pages_by_flow:
        raise ValueError(f"{flow['id']} has no page")


def markdown_links(text):
    for opening in re.finditer(r"\]\(", text):
        position = opening.end()
        start = position
        depth = 1
        while position < len(text):
            character = text[position]
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
                if depth == 0:
                    break
            position += 1
        if depth != 0:
            continue
        target = text[start:position].strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if target:
            yield target.split()[0]


def heading_anchors(text):
    anchors = set()
    seen = {}
    for line in text.splitlines():
        match = re.match(r"^#{1,6}\s+(.*)$", line)
        if not match:
            continue
        title = re.sub(r"`", "", match.group(1))
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")
        index = seen.get(slug, 0)
        seen[slug] = index + 1
        anchors.add(slug if index == 0 else f"{slug}-{index}")
    return anchors


def assert_anchor(path, file_path, link):
    if file_path.suffix != ".md":
        return
    anchor = link.partition("#")[2]
    if anchor and anchor not in heading_anchors(file_path.read_text()):
        raise ValueError(f"{path}: missing anchor {link}")


for path in root.rglob("*.md"):
    for link in markdown_links(path.read_text()):
        if "://" in link:
            continue
        target = link.partition("#")[0]
        if not target:
            assert_anchor(path, path, link)
            continue
        resolved = path.parent / target
        if not resolved.exists():
            raise FileNotFoundError(f"{path}: {link}")
        assert_anchor(path, resolved, link)
allocation = (root / "10-project-management/MASTER-TASK-ALLOCATION.md").read_text()
active = {
    task["id"]: task for task in registries["implementation-tasks"]
    if task["implementation_state"] != "RETIRED"
}
queue = TopologicalSorter()
for task_id, task in active.items():
    pic = task["pic"]
    if pic not in {"PM", "D1", "D2", "D3"} or f"| {pic} | {task['feature']} | {task_id} |" not in allocation:
        raise ValueError(f"{task_id} inconsistent PIC")
    if task["implementation_state"] in {"VERIFIED", "COMPLETED"} and not task["evidence"]:
        raise ValueError(f"{task_id} missing evidence")
    for ref in task["hard_dependencies"] + task["contract_dependencies"]:
        if ref not in features or features[ref].get("lifecycle") == "RETIRED":
            raise ValueError(f"{task_id} unavailable provider {ref}")
    if pic == "PM":
        queue.add(task_id, *task["requires_tasks"])
        for ref in task["requires_tasks"]:
            if ref not in active or active[ref]["pic"] != "PM" or active[ref]["queue_order"] >= task["queue_order"]:
                raise ValueError(f"{task_id} invalid PM prerequisite {ref}")
ordered = sorted(queue.static_order(), key=lambda key: active[key]["queue_order"])
if [active[key]["queue_order"] for key in ordered] != list(range(1, len(ordered) + 1)):
    raise ValueError("Invalid PM queue")
for row in registries["user-flows"] + registries["user-stories"]:
    if row.get("lifecycle") == "RETIRED":
        continue
    roles = {"pengunjung"} if row["feature"] == "FG-01" else {"USER", "ADMIN"}
    if row["actor"] not in roles or row["feature"] == "FG-33" or row.get("route", "").startswith(("/workspace", "/team")):
        raise ValueError(f"{row['id']} invalid actor or retired flow")
for row in registries["tools"] + registries["agents"]:
    if row["entitlement"] != "ai.run" or row["context_source"] != "server":
        raise ValueError(f"{row['id']} invalid AI authorization")
print(f"{len(features)} features, {len(records)} records, links, anchors and dependency graph OK")
print(f"{len(active)} active tasks, {len(ordered)} PM tasks", *ordered)
