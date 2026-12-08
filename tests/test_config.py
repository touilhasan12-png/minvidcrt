from engine.config import load_config, resolve_format


def test_resolve_vertical_override():
    cfg = load_config('config.yaml')
    story = {'meta': {'format': {'orientation': 'horizontal', 'width': 1920, 'height': 1080, 'fps': 24}}}
    fmt = resolve_format(cfg, story, orientation='vertical')
    assert fmt['orientation'] == 'vertical'
    assert fmt['width'] == 1080
    assert fmt['height'] == 1920


def test_even_h264_dimensions():
    cfg = load_config('config.yaml')
    story = {'meta': {'format': {'orientation': 'vertical', 'width': 1081, 'height': 1919, 'fps': 24}}}
    fmt = resolve_format(cfg, story)
    assert fmt['width'] % 2 == 0
    assert fmt['height'] % 2 == 0
