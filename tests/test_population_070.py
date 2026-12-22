"""0.7.0: the simulated population is Brazilian undergraduates (the pilot and the validation study),
not school-age teens: no school-age markers in the style guides or the off-task topic banks."""
import re

from educhatsim.lang import pt_br
from educhatsim.llm import prompts
from educhatsim.sim import offtask

SCHOOL_AGE = re.compile(r"adolescente|ensino (fundamental|m[eé]dio)|recreio|cantina|dever de casa|"
                        r"minha m[aã]e vai me buscar|\bteens?\b|teenager|middle school|high school|recess",
                        re.I)


def _topic_text(topics):
    return [desc for desc, _ in topics.values()] + [l for _, ls in topics.values() for l in ls]


def test_style_guides_describe_undergraduates():
    assert "universitário" in pt_br.STYLE_GUIDE and "undergraduate" in prompts.STYLE_GUIDE
    for guide in (pt_br.STYLE_GUIDE, prompts.STYLE_GUIDE):
        assert not SCHOOL_AGE.search(guide), SCHOOL_AGE.search(guide)


def test_offtask_topics_have_no_school_age_markers():
    for text in _topic_text(pt_br.TOPICS) + _topic_text(offtask.TOPICS):
        assert not SCHOOL_AGE.search(text), text
