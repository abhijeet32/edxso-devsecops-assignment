import pytest
from pydantic import ValidationError
from app.schemas import GenerateRequest

def test_prompt_validation_accepts_valid_prompt():
    assert GenerateRequest(prompt="A fictional product advertisement").prompt.startswith("A fictional")

@pytest.mark.parametrize("prompt", ["", "abc", "x" * 2001])
def test_prompt_validation_rejects_invalid_prompt(prompt):
    with pytest.raises(ValidationError):
        GenerateRequest(prompt=prompt)
