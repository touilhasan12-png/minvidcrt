from engine.config import load_config
from engine.normalizer import normalize_story


def test_normalizer_fills_minimal_story():
    story = {'meta': {'title': 'Test', 'language': 'en'}, 'characters': [], 'world': {}, 'scenes': []}
    out = normalize_story(story, load_config('config.yaml'))
    assert out['characters'][0]['id'] == 'hero'
    assert out['world']['template'] == 'forest_village'
    assert out['scenes'][0]['camera']['shot']


def test_safety_replaces_trademark_terms():
    story = {'meta': {'title': 'Minecraft Test', 'language': 'en'}, 'characters': [{'id': 'steve', 'name': 'Steve'}], 'world': {'template': 'nether'}, 'scenes': [{'id': 's1', 'duration': 4, 'action': 'Steve sees a creeper in Minecraft.'}]}
    out = normalize_story(story, load_config('config.yaml'))
    text = str(out).lower()
    assert 'minecraft' not in text
    assert 'creeper' not in text
