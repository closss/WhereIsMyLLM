from pydantic import BaseModel


class ErrorEnvelope(BaseModel):
    status: str
    code: str
    message: str
    details: dict
    suggestions: list[str]
    trace_id: str

    def to_public_dict(self) -> dict:
        data = self.model_dump()
        key = data.get("details", {}).get("api_key")
        if isinstance(key, str) and len(key) > 6:
            data["details"]["api_key"] = key[:3] + "***" + key[-2:]
        return data
