from contextlib import asynccontextmanager
from token import OP
from sqlmodel import col, select
from fastapi import FastAPI, HTTPException, Query
from typing import Annotated, Optional
import uvicorn
from schemas import Employee, EmployeeUpdate, Salary, SalaryUpdate
from database import create_db_and_tables, SessionDep


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- STARTUP ---
    # Code here runs BEFORE the server starts taking requests
    create_db_and_tables()

    yield  # The server is running and taking requests while paused here

    # --- SHUTDOWN ---
    # Code here runs AFTER you press control+C to stop the server
    print("Cleaning up database connections...")


# Pass the lifespan function into the FastAPI app
app = FastAPI(lifespan=lifespan)


# Add a new employee.
@app.post("/employees", response_model=Employee)
def create_employee(employee: Employee, session: SessionDep) -> Employee:
    session.add(employee)
    session.commit()
    session.refresh(employee)
    return employee


# Get all employees with filtring
@app.get("/employees")
def read_employees(
    session: SessionDep,
    offset: int = 0,  # it means "skip"
    # less than or equall 100, default = 100
    limit: Annotated[int, Query(le=100)] = 100,
    name: Optional[str] = None,
    staff_no: Optional[int] = None,
    position: Optional[str] = None,
) -> list[Employee]:
    query = select(Employee)

    if name:
        # This automatically ignores case on both sides!
        query = query.where(col(Employee.name).ilike(name))

    if staff_no:
        query = query.where(Employee.staff_no == staff_no)

    if position:
        query = query.where(col(Employee.position).ilike(position))

    employees = session.exec(query.offset(offset).limit(limit)).all()
    print(employees)

    if not employees:
        raise HTTPException(status_code=404, detail="Employee not found!")

    return employees


# Get employee by id
@app.get("/employees/{employee_id}")
def get_employee(employee_id: int, session: SessionDep) -> Employee:
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found!")
    print(employee)
    return employee


# Delete an employee
@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: int, session: SessionDep):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found!")
    session.delete(employee)
    session.commit()
    return {"OK": True}


# Update employee
@app.put("/employees/{employee_id}")
def update_employee(
    employee_id: int, employee_update: EmployeeUpdate, session: SessionDep
):
    found_employee = session.get(Employee, employee_id)

    if not found_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    # Extract ONLY the fields the user actually provided
    update_data = employee_update.model_dump(exclude_unset=True)

    # Loop through those fields and update the database object
    for key, value in update_data.items():
        setattr(found_employee, key, value)

    session.add(found_employee)
    session.commit()
    session.refresh(found_employee)

    return found_employee


@app.post("/salaries/{staff_no}", response_model=Salary)
def create_salary_for_employee(staff_no: int, salary: Salary, session: SessionDep):

    db_employee = session.exec(
        select(Employee).where(Employee.staff_no == staff_no)
    ).first()

    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    if db_employee.salaries:
        print(db_employee.name)
        raise HTTPException(
            status_code=409,
            detail=f"You cannot add a new salary. {db_employee.name} already has one.",
        )

    salary.staff_no = staff_no

    session.add(salary)
    session.commit()
    session.refresh(salary)

    return salary


@app.get("/salaries")
def get_salaries(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
    staff_no: Optional[int] = None,
) -> list[Salary]:
    query = select(Salary)

    if staff_no:
        query = query.where(Salary.staff_no == staff_no)

    salaries = session.exec(query.offset(offset).limit(limit)).all()

    if not salaries:
        raise HTTPException(status_code=404, detail="Salaries not found!")

    return salaries


@app.put("/salaries/{staff_no}")
def update_salary(staff_no: int, salary_update: SalaryUpdate, session: SessionDep):

    db_salary = session.exec(select(Salary).where(Salary.staff_no == staff_no)).first()

    if not db_salary:
        raise HTTPException(status_code=404, detail="Salary not found!")

    update_data = salary_update.model_dump(exclude_unset=True)

    if "basic" in update_data:
        if update_data["basic"] < db_salary.basic:
            raise HTTPException(
                status_code=403,
                detail="You cannot enter a new salary less than the current salary!",
            )

    if "allowance" in update_data:
        if (
            db_salary.allowance is not None
            and update_data["allowance"] < db_salary.allowance
        ):
            raise HTTPException(
                status_code=403,
                detail="You cannot enter a new allowance less than the current allowance!",
            )

    for key, value in update_data.items():
        setattr(db_salary, key, value)

    session.add(db_salary)
    session.commit()
    session.refresh(db_salary)

    return db_salary


@app.delete("/salaries/{staff_no}")
def update_salary(staff_no: int, session: SessionDep):

    db_salary = session.exec(select(Salary).where(Salary.staff_no == staff_no)).first()

    if not db_salary:
        raise HTTPException(status_code=404, detail="Salary not found!")

    session.delete(db_salary)
    session.commit()

    return {"OK": True}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
