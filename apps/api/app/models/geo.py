from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Province(Base):
    __tablename__ = "provinces"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name_si: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(120), nullable=False)

    districts: Mapped[list["District"]] = relationship("District", back_populates="province")


class District(Base):
    __tablename__ = "districts"

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    province_code: Mapped[str] = mapped_column(
        String(16), ForeignKey("provinces.code", ondelete="RESTRICT"), nullable=False, index=True
    )
    name_en: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name_si: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(120), nullable=False)

    province: Mapped["Province"] = relationship("Province", back_populates="districts")
