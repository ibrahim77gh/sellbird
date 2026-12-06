"""offer.first_email_shows_entry puts the offer and its proof link in email 1.

By default the first touch is an observation and a question, with no pitch.
Some offers sell on a sample (a video, a demo): with the switch on, email 1
says what is offered and carries the entry offer verbatim, link included.
"""

from types import SimpleNamespace

import pytest
import pytest_asyncio

from harvey.agents.writer import Writer
from harvey.config import OfferConfig
from harvey.models.prospect import Prospect
from harvey.state import StateManager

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
    await w._write_personal_email(await state.get_prospect(pid))
    return brain.prompts[0]


@pytest.mark.asyncio
async def test_default_first_email_has_no_pitch(state):
    prompt = await prompt_for(state, OfferConfig(entry=ENTRY))
    assert "No pitch, no product name." in prompt
    assert ENTRY not in prompt


@pytest.mark.asyncio
async def test_switch_puts_offer_and_link_in_first_email(state):
    prompt = await prompt_for(state, OfferConfig(entry=ENTRY, first_email_shows_entry=True))
    assert "No pitch, no product name." not in prompt
    assert ENTRY in prompt
    assert "https://example.test/sample" in prompt


@pytest.mark.asyncio
async def test_switch_without_entry_keeps_default(state):
    prompt = await prompt_for(state, OfferConfig(first_email_shows_entry=True))
    assert "No pitch, no product name." in prompt


@pytest.mark.asyncio
async def test_config_without_offer_keeps_default(state):
    prompt = await prompt_for(state, None)
    assert "No pitch, no product name." in prompt
