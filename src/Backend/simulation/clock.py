from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class SimulationClock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trading_dates: list[date] = Field(..., min_length=1)
    current_index: int = Field(default=0, ge=0)

    @property
    def current_date(self) -> date:
        idx = min(self.current_index, len(self.trading_dates) - 1)
        return self.trading_dates[idx]

    @property
    def last_processed_date(self) -> date:
        if self.current_index <= 0:
            return self.trading_dates[0]
        idx = min(self.current_index - 1, len(self.trading_dates) - 1)
        return self.trading_dates[idx]

    @property
    def is_complete(self) -> bool:
        return self.current_index >= len(self.trading_dates)

    @property
    def progress_pct(self) -> float:
        return round((min(self.current_index, len(self.trading_dates)) / len(self.trading_dates)) * 100.0, 2)

    def advance(self) -> date | None:
        if self.is_complete:
            return None
        dt = self.trading_dates[self.current_index]
        self.current_index += 1
        return dt