from dataclasses import asdict, dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Roupa:
    id: int
    name: str | None
    image_path: str | None
    tags: list[str] = field(default_factory=list)

    def como_dict(self) -> dict:
        return asdict(self)


class RepositorioRoupas(Protocol):
    def adicionar(self, name: str | None, image_path: str | None, tags: list[str]) -> Roupa: ...

    def listar(self) -> list[Roupa]: ...
