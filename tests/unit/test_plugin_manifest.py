"""The plugin manifests: what /plugin install reads must point at the skill that ships."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    return json.loads((ROOT / ".claude-plugin" / name).read_text(encoding="utf-8"))


def test_the_plugin_points_at_the_skill_folder_that_holds_skill_md():
    plugin = load("plugin.json")

    assert [(ROOT / path / "SKILL.md").is_file() for path in plugin["skills"]] == [True]


def test_the_marketplace_lists_this_plugin_under_the_same_name():
    plugin, market = load("plugin.json"), load("marketplace.json")

    assert [(p["name"], p["source"]) for p in market["plugins"]] == [(plugin["name"], "./")]


def test_the_skill_keeps_the_plugin_name():
    skill = (ROOT / load("plugin.json")["skills"][0] / "SKILL.md").read_text(encoding="utf-8")

    assert re.search(r"^name:\s*fanta-listone\s*$", skill, re.M)
