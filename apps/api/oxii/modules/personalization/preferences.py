from dataclasses import dataclass

CARD_REGISTRY: tuple[str, ...] = (
    "overview",
    "sales",
    "inventory",
    "finance",
    "proactive",
    "learning",
)

DEFAULT_CARD_ORDER: tuple[str, ...] = CARD_REGISTRY
DEFAULT_DENSITY = "comfortable"
DENSITIES: tuple[str, ...] = ("comfortable", "compact")


@dataclass(frozen=True, slots=True)
class Preferences:
    card_order: tuple[str, ...]
    density: str
    version: int


def default_preferences(version: int = 1) -> Preferences:
    return Preferences(DEFAULT_CARD_ORDER, DEFAULT_DENSITY, version)


def validate_preferences(card_order: list[str], density: str, version: int) -> Preferences:
    if tuple(card_order) == ():
        raise ValueError("Card order must not be empty")
    if len(set(card_order)) != len(card_order):
        raise ValueError("Card order must not contain duplicates")
    unknown = [card for card in card_order if card not in CARD_REGISTRY]
    if unknown:
        raise ValueError("Card order contains unregistered cards")
    if set(card_order) != set(CARD_REGISTRY):
        raise ValueError("Card order must include every registered card")
    if density not in DENSITIES:
        raise ValueError("Unsupported information density")
    if version < 1:
        raise ValueError("Preference version must be positive")
    return Preferences(tuple(card_order), density, version)
