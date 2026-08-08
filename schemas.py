from pydantic import Field
from sqlmodel import Field, Relationship, SQLModel


# The Employee Model (table=True): Because you added table=True, this isn't just a normal data schema. It tells SQLModel: "Turn this Python class into a real SQLite database table." The Field() functions define your columns (like making id the primary key).
class Employee(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    staff_no: int | None = Field(default=None, unique=True, index=True)
    position: str

    salaries: list["Salary"] = Relationship(back_populates="employee")


class EmployeeUpdate(SQLModel):
    name: str | None = None
    staff_no: int | None = None
    position: str | None = None


class Salary(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    basic: float = Field(index=True)
    allowance: float | None = Field(default=None, index=True)

    staff_no: int = Field(foreign_key="employee.staff_no")
    employee: Employee | None = Relationship(back_populates="salaries")


class SalaryUpdate(SQLModel):
    basic: float | None = None
    allowance: float | None = None
    