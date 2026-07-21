from schemas.agent import CaregiverConstraints, ToolResult


class DoctorRegistryTool:
    """Searches the demo's local doctor registry; no external hospital data is used."""

    _doctors = (
        {
            "name": "Dr Masud",
            "specialty": "Obstetrics & Gynecology",
            "hospital": "Dhaka Medical College Hospital",
            "status": "Offline",
            "nextAvailableTime": "Tomorrow 09:00",
            "gender": "Male",
            "consultationFee": 1200,
        },
        {
            "name": "Dr Probha",
            "specialty": "Obstetrics & Gynecology",
            "hospital": "Central Women's Hospital",
            "status": "Available",
            "nextAvailableTime": "Now",
            "gender": "Female",
            "consultationFee": 1500,
        },
        {
            "name": "Dr Rahman",
            "specialty": "Obstetrics & Gynecology",
            "hospital": "City General Hospital",
            "status": "Available",
            "nextAvailableTime": "In 12 minutes",
            "gender": "Male",
            "consultationFee": 550,
        },
        {
            "name": "Dr Sultana",
            "specialty": "Maternal-Fetal Medicine",
            "hospital": "National Mothercare Centre",
            "status": "In Surgery",
            "nextAvailableTime": "In 90 minutes",
            "gender": "Female",
            "consultationFee": 1800,
        },
        {
            "name": "Dr Karim",
            "specialty": "Emergency Medicine",
            "hospital": "Metro Emergency Hospital",
            "status": "Available",
            "nextAvailableTime": "Now",
            "gender": "Male",
            "consultationFee": 1000,
        },
        {
            "name": "Dr Nahar",
            "specialty": "Obstetrics & Gynecology",
            "hospital": "Green Life Hospital",
            "status": "Offline",
            "nextAvailableTime": "Tomorrow 10:00",
            "gender": "Female",
            "consultationFee": 900,
        },
        {
            "name": "Dr Islam",
            "specialty": "Anaesthesiology",
            "hospital": "Central Women's Hospital",
            "status": "Available",
            "nextAvailableTime": "Now",
            "gender": "Male",
            "consultationFee": 900,
        },
        {
            "name": "Dr Chowdhury",
            "specialty": "Maternal-Fetal Medicine",
            "hospital": "City General Hospital",
            "status": "Busy",
            "nextAvailableTime": "In 45 minutes",
            "gender": "Male",
            "consultationFee": 1300,
        },
        {
            "name": "Dr Akter",
            "specialty": "Obstetrics & Gynecology",
            "hospital": "National Mothercare Centre",
            "status": "Available",
            "nextAvailableTime": "Now",
            "gender": "Female",
            "consultationFee": 750,
        },
    )

    def execute(
        self,
        specialty: str = "Obstetrics & Gynecology",
        constraints: CaregiverConstraints | None = None,
        excluded_names: list[str] | None = None,
    ) -> ToolResult:
        constraints = constraints or CaregiverConstraints()
        matching = [doctor for doctor in self._doctors if doctor["specialty"] == specialty]
        available = [doctor for doctor in matching if doctor["status"] == "Available"]
        if excluded_names:
            available = [doctor for doctor in available if doctor["name"] not in excluded_names]
        if constraints.maxFee is not None:
            available = [
                doctor for doctor in available if doctor["consultationFee"] <= constraints.maxFee
            ]
        if constraints.preferredHospital:
            available = [
                doctor
                for doctor in available
                if doctor["hospital"] == constraints.preferredHospital
            ]
        if constraints.avoidHospital:
            available = [
                doctor for doctor in available if doctor["hospital"] != constraints.avoidHospital
            ]
        if constraints.doctorGender:
            available = [
                doctor for doctor in available if doctor["gender"] == constraints.doctorGender
            ]
        candidate = next(iter(available), None)
        area_notice = (
            " Area preference understood, but the local demo registry does not contain geographic "
            "coordinates. Continuing using the available constraints."
            if constraints.preferredArea
            else ""
        )
        if candidate is None:
            closest = min(
                [
                    doctor
                    for doctor in matching
                    if constraints.maxFee is not None
                    and doctor["consultationFee"] > constraints.maxFee
                ],
                key=lambda doctor: int(doctor["consultationFee"]),
                default=None,
            )
            suggestion = (
                f" The closest available option is {closest['name']} "
                f"(BDT {closest['consultationFee']}). Would you like to proceed?"
                if closest
                else ""
            )
            return ToolResult(
                success=False,
                summary="No available doctor satisfies all requested constraints."
                + area_notice
                + suggestion,
            )
        unavailable = next((doctor for doctor in matching if doctor["status"] != "Available"), None)
        prefix = (
            f"{unavailable['name']} is unavailable; alternative {candidate['name']} is available. "
            f"Consultation fee: BDT {candidate['consultationFee']}. "
            f"Next availability: {candidate['nextAvailableTime']}."
            if unavailable
            else (
                f"{candidate['name']} is available. "
                f"Consultation fee: BDT {candidate['consultationFee']}. "
                f"Next availability: {candidate['nextAvailableTime']}."
            )
        )
        return ToolResult(
            success=True,
            summary=prefix + area_notice,
            data={
                "doctorName": candidate["name"],
                "specialty": candidate["specialty"],
                "hospital": candidate["hospital"],
                "status": candidate["status"],
                "nextAvailableTime": candidate["nextAvailableTime"],
                "gender": candidate["gender"],
                "consultationFee": candidate["consultationFee"],
                "unavailableDoctor": unavailable["name"] if unavailable else None,
            },
        )
