"""Seed non-production demo users and patients.

Run after migrations with: python -m app.scripts.seed
"""
from datetime import date

from app.db.session import SessionLocal
from app.models import Patient, Role, User
from app.repositories.users import UserRepository
from app.services.security import hash_password


def seed() -> None:
    db = SessionLocal()
    try:
        users = [
            ("System Administrator", "admin@example.com", Role.ADMIN),
            ("Demo Provider", "provider@example.com", Role.PROVIDER),
            ("Demo Reviewer", "reviewer@example.com", Role.REVIEWER),
        ]
        user_repository = UserRepository()
        for full_name, email, role in users:
            if not user_repository.get_by_email(db, email):
                db.add(User(full_name=full_name, email=email, password_hash=hash_password("ChangeMe123!"), role=role))

        patients = [
            ("Avery", "Brooks", date(1982, 4, 14), "female", "DEMO-1001", "Acme Health"),
            ("Jordan", "Carter", date(1975, 9, 22), "male", "DEMO-1002", "Blue Harbor"),
            ("Taylor", "Davis", date(1991, 1, 8), "nonbinary", "DEMO-1003", "Acme Health"),
            ("Morgan", "Ellis", date(1968, 6, 30), "female", "DEMO-1004", "Northstar Care"),
            ("Riley", "Foster", date(2000, 11, 3), "male", "DEMO-1005", "Blue Harbor"),
        ]
        existing_mrns = {mrn for (mrn,) in db.query(Patient.mrn).all()}
        for first_name, last_name, dob, gender, mrn, insurer in patients:
            if mrn not in existing_mrns:
                db.add(Patient(first_name=first_name, last_name=last_name, dob=dob, gender=gender, mrn=mrn, insurance_provider=insurer))
        db.commit()
        print("Demo data seeded. All demo users use password: ChangeMe123!")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
