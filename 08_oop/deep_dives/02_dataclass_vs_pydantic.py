"""
TOPIC: OOP > dataclass vs Pydantic
QUESTION: Dataclass vs Pydantic model: when do you use each?

SUMMARY: @dataclass generates __init__/__repr__/__eq__ but does NOT validate
         types at runtime. Fast, stdlib, good for INTERNAL domain objects.
         Pydantic BaseModel VALIDATES and coerces external data (API payloads,
         LLM JSON output, config), serializes (model_dump/model_dump_json) and
         generates JSON Schema (used for LLM structured output / tool calling).
         Neither guarantees the LLM output is factually correct.
KEY IDEA: Pydantic at boundaries; dataclasses for internal data.
KEYWORDS: dataclass, pydantic, BaseModel, validation, Field, model_validate_json,
          model_dump, JSON schema, field_validator, frozen, default_factory,
          __post_init__, structured output, pydantic-settings

LEVELS:
  L1 basic      - dataclass (frozen, default_factory) vs no validation
  L2 variant    - dataclass __post_init__ manual validation
  L3 production - Pydantic: Field constraints, validator, parse LLM JSON, JSON Schema
                  (runs only if `pip install pydantic`)
"""
from dataclasses import asdict, dataclass, field


# ---- L1 --------------------------------------------------------------------
@dataclass(frozen=True)                     # immutable + hashable
class Answer:
    text: str
    confidence: float
    sources: list[str] = field(default_factory=list)   # NEVER `= []`


# ---- L2 --------------------------------------------------------------------
@dataclass
class ValidatedAnswer:
    text: str
    confidence: float

    def __post_init__(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be in [0, 1]")


if __name__ == "__main__":
    a = Answer("hi", "not a float")          # type: ignore  -> NO runtime error!
    print("L1 dataclass accepts wrong type:", a, asdict(a))
    try:
        ValidatedAnswer("hi", 1.5)
    except ValueError as e:
        print("L2 __post_init__:", e)

    # ---- L3 ----
    try:
        from pydantic import BaseModel, Field, ValidationError, field_validator
    except ImportError:
        print("L3 skipped: pip install pydantic")
        raise SystemExit

    class ApiResponse(BaseModel):
        text: str = Field(min_length=1)
        confidence: float = Field(ge=0, le=1)
        tags: list[str] = []                 # pydantic copies defaults, this is safe

        @field_validator("text")
        @classmethod
        def strip(cls, v: str) -> str:
            return v.strip()

    raw = '{"text": "  hello ", "confidence": "0.8"}'      # "0.8" coerced to float
    r = ApiResponse.model_validate_json(raw)
    print("L3 parsed:", r, "| dump:", r.model_dump())
    try:
        ApiResponse.model_validate({"text": "x", "confidence": 1.5})
    except ValidationError as e:
        print("L3 ValidationError:", e.errors()[0]["msg"])
    print("L3 JSON schema keys:", list(ApiResponse.model_json_schema()["properties"]))
    internal = Answer(**r.model_dump(include={"text", "confidence"}))   # boundary -> domain
    print("L3 to dataclass:", internal)
