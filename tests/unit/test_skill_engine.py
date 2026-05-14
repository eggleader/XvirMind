from core.skill_engine import SkillEngine


def test_skill_engine_load_compile():
    engine = SkillEngine("skills")
    skill = engine.load_skill("compile")
    assert skill["name"] == "compile"
