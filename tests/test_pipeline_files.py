from pathlib import Path


def test_required_runtime_files_exist():
    for path in ['scripts/run_pipeline.py','scripts/install_colab.sh','blender/main_scene.py','schemas/story.schema.json','prompts/story_generator.txt']:
        assert Path(path).exists(), path
