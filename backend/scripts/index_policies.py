"""Import bundled development policy samples, then index them in Azure AI Search."""
import shutil
from pathlib import Path
from app.db.session import SessionLocal
from app.models import Policy
from app.services.policy_service import get_policy_service

SAMPLES = [("Blue Shield", "MRI Prior Authorization", "MRI", "BlueShield/mri_prior_authorization.md"), ("UnitedHealth", "CT Scan Prior Authorization", "CT Scan", "UnitedHealth/ct_scan.md"), ("Aetna", "Physical Therapy Prior Authorization", "Physical Therapy", "Aetna/physical_therapy.md"), ("Cigna", "Biologic Infusion Prior Authorization", "Biologic Infusion", "Cigna/biologic_infusion.md"), ("Blue Shield", "Cardiac Catheterization Prior Authorization", "Cardiac Catheterization", "BlueShield/cardiac_catheterization.md")]
def main() -> None:
    db = SessionLocal(); service = get_policy_service(); source_root = Path(__file__).parents[2] / "sample_policies"
    try:
        for payer, title, category, source in SAMPLES:
            if not db.query(Policy).filter_by(title=title, payer=payer).first():
                target = service.settings.policy_storage_dir / source.replace("/", "_"); shutil.copyfile(source_root / source, target); db.add(Policy(payer=payer, title=title, category=category, source=f"policies/{target.name}"))
        db.commit(); print(f"Indexed {service.index_policies(db)} policy chunks")
    finally: db.close()
if __name__ == "__main__": main()
