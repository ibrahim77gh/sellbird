"""offer.first_email_shows_entry: email 1 names what is offered and carries
the entry offer verbatim, link included.

By default email 1 offers the entry as a question and doesn't name the
product. Offers that sell on a sample (a video, a demo) need the product
named and the link copied as written.
"""

from types import SimpleNamespace

import pytest
import pytest_asyncio

from sellbird.agents.writer import Writer
from sellbird.config import OfferConfig
from sellbird.models.prospect import Prospect
from sellbird.state import StateManager

ENTRY = "Watch the sample ad: https://example.test/sample"


class RecordingBrain:
    def __init__(self):
        self.prompts = []

    def load_skills_for_agent(self, name):
        return ""

    def load_prompt(self, name, **kw):
        return "prompt"

    async def think_json(self, prompt, **kw):
        self.prompts.append(prompt)
        return {"subject": "hi", "body": "Hi"}


def config(offer):
    return SimpleNamespace(
        channels=SimpleNamespace(email=SimpleNamespace(provider="smtp", require_approval=True)),
        product=SimpleNamespace(name="Story video ads", description="D", key_benefits=[],
                                pricing="", offer=offer),
        persona=SimpleNamespace(name="S", company="C", role="R", tone="t"),
        humanizer=SimpleNamespace(enabled=False),
    )


@pytest_asyncio.fixture
async def state(tmp_path):
    s = StateManager(str(tmp_path / "w.db"))
    await s.init_db()
    return s


async def prompt_for(state, offer):
    pid = await state.add_prospect(Prospect(
        first_name="Ana", last_name="Doe", title="Founder", company="Ana Co",
        industry="Clothing", email="ana@x.test", email_status="verified"))
    brain = RecordingBrain()
    w = Writer(brain, state, config(offer))
    w.skills = ""
    w.email_rules = ""
    await w._write_personal_email(await state.get_prospect(pid))
    return brain.prompts[0]


@pytest.mark.asyncio
async def test_default_first_email_has_no_pitch(state):
    prompt = await prompt_for(state, OfferConfig(entry=ENTRY))
    assert "Don't name the product." in prompt
    assert "copied exactly as written" not in prompt


@pytest.mark.asyncio
async def test_switch_puts_offer_and_link_in_first_email(state):
    prompt = await prompt_for(state, OfferConfig(entry=ENTRY, first_email_shows_entry=True))
    assert "Don't name the product." not in prompt
    assert "copied exactly as written" in prompt
    assert "(Story video ads)" in prompt
    assert ENTRY in prompt


@pytest.mark.asyncio
async def test_switch_without_entry_keeps_default(state):
    prompt = await prompt_for(state, OfferConfig(first_email_shows_entry=True))
    assert "Don't name the product." in prompt


@pytest.mark.asyncio
async def test_config_without_offer_keeps_default(state):
    prompt = await prompt_for(state, None)
    assert "Don't name the product." in prompt
