# Audit #6 — Hidden Bugs & Code Smells

## ✅ Completed (All Items)
- [x] 1. FK Cascade Rules — Add ondelete="CASCADE" to attendance/leave FK
- [x] 2. DB Constraints — Add department_code + Leave date CheckConstraint
- [x] 3. Timezone — Replace datetime.utcnow() with datetime.now(timezone.utc) in all models, services, routes
- [x] 4. Hardcoded Status Strings — Use constants.py enums in attendance routes/services
- [x] 5. Template Business Logic — Add total_days property to Leave
- [x] 6. Employee State Validation — Check active + face before check-in/check-out
- [x] 7. Route Duplication — Shared admin_required decorator in app/auth/decorators.py
- [x] 8. (N/A) 
- [x] 9. Soft Delete — is_active=False instead of hard delete in employee/services.py
- [x] 10. (N/A)
- [x] 11. Safe Face Training — Temp file → validate → replace in face/trainer.py
- [x] 12. File Paths — Path(app.instance_path) instead of relative in face/services.py
- [x] 13. App Config — Create app/config/ module for settings

