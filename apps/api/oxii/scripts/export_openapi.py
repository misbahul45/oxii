"""Export the FastAPI OpenAPI schema without starting a service.

This module generates the OpenAPI schema by running the FastAPI application
and capturing its OpenAPI document. It is used by the Orval code generator
to produce a typed API client.
"""

import importlib
import json
import sys
from pathlib import Path

# Ensure the oxii package can be imported
_repo_root = Path(__file__).parent.parent.parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

# Import the FastAPI app creator from the actual application
importlib.import_module("oxii.main")
from oxii.main import create_app


def main() -> None:
    """Run the OpenAPI export and print JSON to stdout."""
    app = create_app()
    document = app.openapi()

    if not document or "openapi" not in document:
        print("Failed to generate OpenAPI document", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(document, indent=2))


if __name__ == "__main__":
    main()