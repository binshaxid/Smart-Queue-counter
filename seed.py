"""
QueueFlow Database Seeder
Populates initial Admin, Categories, Counters, and Demonstration Tokens.
"""

from datetime import datetime, timedelta
from app import create_app
from models import db, Admin, ServiceCategory, ServiceCounter, Customer, Token, QueueHistory

def seed_database():
    app = create_app()
    with app.app_context():
        print("🌱 Initializing QueueFlow database tables...")
        db.create_all()

        # 1. Seed Administrator
        admin = Admin.query.filter_by(username="admin").first()
        if not admin:
            admin = Admin(
                username="admin",
                full_name="Chief Administrator"
            )
            admin.set_password("admin123")
            db.session.add(admin)
            print("  ✅ Created default admin account: 'admin' / 'admin123'")
        else:
            print("  ℹ️ Admin account already exists.")

        # 2. Seed Service Categories
        categories_data = [
            {
                "code": "GEN",
                "name": "General Enquiry",
                "desc": "General campus queries, visitor information, and guidance.",
                "avg_time": 4
            },
            {
                "code": "FEE",
                "name": "Fee Payment & Accounts",
                "desc": "Tuition fees, receipts, scholarship queries, and bank dues.",
                "avg_time": 6
            },
            {
                "code": "DOC",
                "name": "Document Verification",
                "desc": "Certificates, bonafide letters, marksheets, and transcripts.",
                "avg_time": 8
            },
            {
                "code": "SUP",
                "name": "Student Support",
                "desc": "Academic mentoring, grievance redressal, and guidance.",
                "avg_time": 10
            },
            {
                "code": "CAN",
                "name": "Canteen Express",
                "desc": "Meal coupons, canteen tokens, and bulk meal reservations.",
                "avg_time": 3
            }
        ]

        created_categories = {}
        for cat in categories_data:
            existing_cat = ServiceCategory.query.filter_by(category_code=cat["code"]).first()
            if not existing_cat:
                new_cat = ServiceCategory(
                    category_code=cat["code"],
                    category_name=cat["name"],
                    description=cat["desc"],
                    avg_service_time_mins=cat["avg_time"],
                    is_active=True
                )
                db.session.add(new_cat)
                db.session.flush()
                created_categories[cat["code"]] = new_cat
                print(f"  ✅ Created Category: {cat['name']} [{cat['code']}]")
            else:
                created_categories[cat["code"]] = existing_cat

        # 3. Seed Service Counters
        counters_data = [
            ("Counter 1 - General Help", created_categories.get("GEN")),
            ("Counter 2 - Accounts & Fees", created_categories.get("FEE")),
            ("Counter 3 - Verification Desk", created_categories.get("DOC")),
            ("Counter 4 - Student Affairs", created_categories.get("SUP")),
            ("Counter 5 - Canteen Express", created_categories.get("CAN")),
        ]

        created_counters = []
        for name, category_obj in counters_data:
            existing_counter = ServiceCounter.query.filter_by(counter_name=name).first()
            if not existing_counter:
                new_counter = ServiceCounter(
                    counter_name=name,
                    service_category_id=category_obj.id if category_obj else None,
                    is_active=True
                )
                db.session.add(new_counter)
                db.session.flush()
                created_counters.append(new_counter)
                print(f"  ✅ Created Service Counter: {name}")
            else:
                created_counters.append(existing_counter)

        db.session.commit()

        # 4. Seed Demonstration Tokens for immediate presentation readiness
        token_count = Token.query.count()
        if token_count == 0:
            print("  🎯 Seeding realistic demonstration tokens for presentation scenario...")
            now = datetime.now()

            demo_customers = [
                ("Aarav Sharma", "GEN", "completed", now - timedelta(minutes=45), now - timedelta(minutes=35), now - timedelta(minutes=28)),
                ("Priya Patel", "FEE", "completed", now - timedelta(minutes=30), now - timedelta(minutes=24), now - timedelta(minutes=15)),
                ("Rohan Gupta", "DOC", "serving", now - timedelta(minutes=18), now - timedelta(minutes=6), None),
                ("Sneha Reddy", "GEN", "waiting", now - timedelta(minutes=10), None, None),
                ("Vikram Singh", "FEE", "waiting", now - timedelta(minutes=5), None, None),
                ("Ananya Verma", "DOC", "waiting", now - timedelta(minutes=2), None, None),
            ]

            seq = 1
            for cust_name, cat_code, status, c_time, called_time, comp_time in demo_customers:
                cust = Customer(name=cust_name)
                db.session.add(cust)
                db.session.flush()

                cat = created_categories.get(cat_code)
                tok_num = f"Q{seq:03d}"
                seq += 1

                counter_id = created_counters[0].id if status in ("serving", "completed") else None

                tok = Token(
                    token_number=tok_num,
                    customer_id=cust.id,
                    service_category_id=cat.id if cat else 1,
                    counter_id=counter_id,
                    status=status,
                    created_at=c_time,
                    called_at=called_time,
                    completed_at=comp_time
                )
                db.session.add(tok)
                db.session.flush()

                # History log
                db.session.add(QueueHistory(
                    token_id=tok.id,
                    action="GENERATED",
                    action_time=c_time,
                    performed_by="Customer Kiosk",
                    description=f"Token {tok_num} generated for {cust_name}"
                ))

                if called_time:
                    db.session.add(QueueHistory(
                        token_id=tok.id,
                        action="CALLED",
                        action_time=called_time,
                        performed_by="Admin (System)",
                        description=f"Called to Counter 1"
                    ))

                if comp_time:
                    db.session.add(QueueHistory(
                        token_id=tok.id,
                        action="COMPLETED",
                        action_time=comp_time,
                        performed_by="Admin (System)",
                        description=f"Service successfully completed"
                    ))

            db.session.commit()
            print("  ✅ Seeded 6 realistic demonstration tokens (2 Completed, 1 Serving, 3 Waiting).")

        print("\n✨ Database seeding completed successfully!")
        print("   Ready for live demonstration.\n")

if __name__ == "__main__":
    seed_database()
