from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional, List
from sqlalchemy import func
from models import db, Token, Customer, ServiceCategory, ServiceCounter, QueueHistory

class QueueService:
    """Service handling all business and transaction logic for QueueFlow."""

    @staticmethod
    def generate_token_number() -> str:
        """
        Generates the next sequential token number (e.g. Q001, Q002, Q003).
        Extracts numeric sequence from the most recently issued token.
        """
        last_token = Token.query.order_by(Token.id.desc()).first()
        if not last_token or not last_token.token_number:
            return "Q001"

        digits = "".join(ch for ch in last_token.token_number if ch.isdigit())
        if digits:
            next_num = int(digits) + 1
            return f"Q{next_num:03d}"

        total_tokens = db.session.query(func.count(Token.id)).scalar() or 0
        return f"Q{total_tokens + 1:03d}"

    @classmethod
    def create_token(
        cls,
        customer_name: str,
        category_id: int,
        phone: Optional[str] = None,
        performed_by: str = "Customer Self-Service"
    ) -> Dict[str, Any]:
        """Creates a new customer and generates a unique token in waiting state."""
        customer_name = (customer_name or "").strip()
        if not customer_name:
            raise ValueError("Customer name cannot be empty.")

        category = db.session.get(ServiceCategory, category_id)
        if not category or not category.is_active:
            raise ValueError("Selected service category is invalid or currently inactive.")

        try:
            # 1. Create Customer
            customer = Customer(name=customer_name, phone=phone.strip() if phone else None)
            db.session.add(customer)
            db.session.flush() # Populate customer.id

            # 2. Generate unique token number
            token_number = cls.generate_token_number()

            # 3. Create Token
            token = Token(
                token_number=token_number,
                customer_id=customer.id,
                service_category_id=category.id,
                status="waiting",
                created_at=datetime.now()
            )
            db.session.add(token)
            db.session.flush()

            # 4. Record in Queue History
            history = QueueHistory(
                token_id=token.id,
                action="GENERATED",
                action_time=datetime.now(),
                performed_by=performed_by,
                description=f"Token {token_number} generated for {customer_name} ({category.category_name})"
            )
            db.session.add(history)
            db.session.commit()

            # Calculate position and wait time
            position = cls.get_token_position(token.id)
            wait_time = cls.calculate_estimated_wait_time(token.id)

            return {
                "success": True,
                "token": token.to_dict(position=position, wait_time=wait_time),
                "message": f"Token {token_number} generated successfully!"
            }

        except Exception as e:
            db.session.rollback()
            raise e

    @classmethod
    def get_token_position(cls, token_id: int) -> Optional[int]:
        """Calculates queue position among waiting tokens in the same category or overall."""
        token = db.session.get(Token, token_id)
        if not token or token.status != "waiting":
            return None

        # Count waiting tokens created on or before this token in the category
        position = Token.query.filter(
            Token.status == "waiting",
            Token.service_category_id == token.service_category_id,
            Token.id <= token.id
        ).count()
        return position

    @classmethod
    def calculate_estimated_wait_time(cls, token_id: int) -> Optional[int]:
        """
        Calculates estimated waiting time in minutes:
        Estimated Waiting Time = (Position Ahead) * Category Average Service Time.
        """
        token = db.session.get(Token, token_id)
        if not token or token.status != "waiting":
            return 0

        # Number of tokens strictly ahead in line
        ahead_count = Token.query.filter(
            Token.status == "waiting",
            Token.service_category_id == token.service_category_id,
            Token.id < token.id
        ).count()

        avg_time = token.service_category.avg_service_time_mins if token.service_category else 5
        return max(1, ahead_count * avg_time)

    @classmethod
    def call_next_token(
        cls,
        counter_id: Optional[int] = None,
        category_id: Optional[int] = None,
        token_id: Optional[int] = None,
        performed_by: str = "Admin"
    ) -> Dict[str, Any]:
        """
        Calls the next waiting token.
        If counter currently has a token serving, completes it first to enforce one active token per counter.
        """
        try:
            counter = None
            if counter_id:
                counter = db.session.get(ServiceCounter, counter_id)

            # If a token is currently serving at this counter, auto-complete it
            if counter_id:
                current_serving = Token.query.filter_by(
                    counter_id=counter_id,
                    status="serving"
                ).first()
                if current_serving:
                    current_serving.status = "completed"
                    current_serving.completed_at = datetime.now()
                    db.session.add(QueueHistory(
                        token_id=current_serving.id,
                        action="COMPLETED",
                        action_time=datetime.now(),
                        performed_by=performed_by,
                        description=f"Auto-completed at {counter.counter_name if counter else 'Counter'} upon calling next token"
                    ))

            # Select token to call
            if token_id:
                token = db.session.get(Token, token_id)
                if not token or token.status != "waiting":
                    raise ValueError(f"Token is not eligible to be called (Status: {token.status if token else 'Not found'}).")
            else:
                # Query oldest waiting token
                query = Token.query.filter_by(status="waiting").order_by(Token.created_at.asc(), Token.id.asc())
                if category_id:
                    query = query.filter_by(service_category_id=category_id)
                elif counter and counter.service_category_id:
                    query = query.filter_by(service_category_id=counter.service_category_id)

                token = query.first()
                if not token:
                    raise ValueError("No customers currently waiting in the queue.")

            # Assign to counter and mark serving
            token.status = "serving"
            token.called_at = datetime.now()
            if counter_id:
                token.counter_id = counter_id
            elif not token.counter_id:
                # Auto-assign first active counter for the category if available
                first_counter = ServiceCounter.query.filter_by(
                    service_category_id=token.service_category_id,
                    is_active=True
                ).first()
                if first_counter:
                    token.counter_id = first_counter.id

            db.session.add(QueueHistory(
                token_id=token.id,
                action="CALLED",
                action_time=datetime.now(),
                performed_by=performed_by,
                description=f"Called to {token.assigned_counter.counter_name if token.assigned_counter else 'Service Counter'}"
            ))

            db.session.commit()
            return {
                "success": True,
                "token": token.to_dict(),
                "message": f"Token {token.token_number} is now serving at {token.assigned_counter.counter_name if token.assigned_counter else 'Counter 1'}!"
            }

        except Exception as e:
            db.session.rollback()
            raise e

    @classmethod
    def complete_token(cls, token_id: int, performed_by: str = "Admin") -> Dict[str, Any]:
        """Marks a token as completed."""
        token = db.session.get(Token, token_id)
        if not token:
            raise ValueError("Token not found.")
        if token.status != "serving":
            raise ValueError(f"Cannot complete token {token.token_number} because its status is '{token.status}', not 'serving'.")

        try:
            token.status = "completed"
            token.completed_at = datetime.now()

            db.session.add(QueueHistory(
                token_id=token.id,
                action="COMPLETED",
                action_time=datetime.now(),
                performed_by=performed_by,
                description=f"Service completed for Token {token.token_number}"
            ))
            db.session.commit()
            return {"success": True, "token": token.to_dict(), "message": f"Token {token.token_number} marked as completed."}
        except Exception as e:
            db.session.rollback()
            raise e

    @classmethod
    def skip_token(cls, token_id: int, performed_by: str = "Admin") -> Dict[str, Any]:
        """Marks a token as skipped (customer was not present or requested deferral)."""
        token = db.session.get(Token, token_id)
        if not token:
            raise ValueError("Token not found.")

        try:
            token.status = "skipped"
            db.session.add(QueueHistory(
                token_id=token.id,
                action="SKIPPED",
                action_time=datetime.now(),
                performed_by=performed_by,
                description=f"Token {token.token_number} skipped"
            ))
            db.session.commit()
            return {"success": True, "token": token.to_dict(), "message": f"Token {token.token_number} marked as skipped."}
        except Exception as e:
            db.session.rollback()
            raise e

    @classmethod
    def recall_token(cls, token_id: int, performed_by: str = "Admin") -> Dict[str, Any]:
        """Re-calls an active serving token to re-trigger announcement and sound chime."""
        token = db.session.get(Token, token_id)
        if not token:
            raise ValueError("Token not found.")
        if token.status != "serving":
            raise ValueError(f"Only actively serving tokens can be recalled (current: '{token.status}').")

        try:
            db.session.add(QueueHistory(
                token_id=token.id,
                action="RECALLED",
                action_time=datetime.now(),
                performed_by=performed_by,
                description=f"Token {token.token_number} recalled at {token.assigned_counter.counter_name if token.assigned_counter else 'Counter'}"
            ))
            db.session.commit()
            return {"success": True, "token": token.to_dict(), "message": f"Token {token.token_number} recalled."}
        except Exception as e:
            db.session.rollback()
            raise e

    @classmethod
    def cancel_token(cls, token_id: int, performed_by: str = "Admin", reason: str = "") -> Dict[str, Any]:
        """Cancels a token and removes it from active waiting queue."""
        token = db.session.get(Token, token_id)
        if not token:
            raise ValueError("Token not found.")

        try:
            token.status = "cancelled"
            db.session.add(QueueHistory(
                token_id=token.id,
                action="CANCELLED",
                action_time=datetime.now(),
                performed_by=performed_by,
                description=f"Token {token.token_number} cancelled: {reason}" if reason else f"Token {token.token_number} cancelled"
            ))
            db.session.commit()
            return {"success": True, "token": token.to_dict(), "message": f"Token {token.token_number} cancelled."}
        except Exception as e:
            db.session.rollback()
            raise e

    @classmethod
    def reset_queue(cls, performed_by: str = "Admin") -> Dict[str, Any]:
        """
        Resets active queue by cancelling all currently waiting or serving tokens.
        Preserves history for audit purposes.
        """
        try:
            active_tokens = Token.query.filter(Token.status.in_(["waiting", "serving"])).all()
            count = len(active_tokens)
            for t in active_tokens:
                t.status = "cancelled"
                db.session.add(QueueHistory(
                    token_id=t.id,
                    action="RESET",
                    action_time=datetime.now(),
                    performed_by=performed_by,
                    description="Session queue reset by administrator."
                ))
            db.session.commit()
            return {"success": True, "count": count, "message": f"Queue reset completed. {count} active tokens cleared."}
        except Exception as e:
            db.session.rollback()
            raise e

    @classmethod
    def get_public_display_data(cls) -> Dict[str, Any]:
        """Returns full data payload for TV Display screen."""
        serving_tokens = Token.query.filter_by(status="serving").order_by(Token.called_at.desc()).all()
        current_serving = serving_tokens[0].to_dict() if serving_tokens else None

        next_token_obj = Token.query.filter_by(status="waiting").order_by(Token.created_at.asc(), Token.id.asc()).first()
        next_token = next_token_obj.to_dict() if next_token_obj else None

        recently_completed_objs = Token.query.filter_by(status="completed").order_by(Token.completed_at.desc()).limit(5).all()
        recently_completed = [t.to_dict() for t in recently_completed_objs]

        waiting_count = Token.query.filter_by(status="waiting").count()
        avg_wait = waiting_count * 5 if waiting_count > 0 else 0

        counters = ServiceCounter.query.filter_by(is_active=True).all()
        counters_data = []
        for c in counters:
            serving_at_counter = Token.query.filter_by(counter_id=c.id, status="serving").first()
            counters_data.append({
                "counter_name": c.counter_name,
                "category_name": c.service_category.category_name if c.service_category else "All Services",
                "current_token": serving_at_counter.token_number if serving_at_counter else "Idle"
            })

        return {
            "current_serving": current_serving,
            "all_serving": [t.to_dict() for t in serving_tokens],
            "next_token": next_token,
            "recently_completed": recently_completed,
            "waiting_count": waiting_count,
            "estimated_wait_time": avg_wait,
            "counters": counters_data,
            "server_time": datetime.now().strftime("%I:%M:%S %p"),
            "server_date": datetime.now().strftime("%A, %B %d, %Y")
        }

    @classmethod
    def get_dashboard_statistics(cls) -> Dict[str, Any]:
        """Calculates key metrics and analytics for Admin Dashboard & Chart.js."""
        all_tokens = Token.query.all()
        total_generated = len(all_tokens)
        currently_waiting = sum(1 for t in all_tokens if t.status == "waiting")
        currently_serving = sum(1 for t in all_tokens if t.status == "serving")
        successfully_completed = sum(1 for t in all_tokens if t.status == "completed")
        skipped_cancelled = sum(1 for t in all_tokens if t.status in ("skipped", "cancelled"))

        wait_durations = [
            (t.called_at - t.created_at).total_seconds() / 60.0
            for t in all_tokens if t.called_at and t.created_at
        ]
        avg_wait_minutes = round(sum(wait_durations) / len(wait_durations), 1) if wait_durations else 4.5

        service_durations = [
            (t.completed_at - t.called_at).total_seconds() / 60.0
            for t in all_tokens if t.completed_at and t.called_at
        ]
        avg_service_minutes = round(sum(service_durations) / len(service_durations), 1) if service_durations else 5.2

        hourly_labels = [f"{h:02d}:00" for h in range(8, 19)]
        hourly_counts = [0] * len(hourly_labels)
        for tok in all_tokens:
            if tok.created_at:
                h = tok.created_at.hour
                if 8 <= h <= 18:
                    hourly_counts[h - 8] += 1

        categories = ServiceCategory.query.filter_by(is_active=True).all()
        category_labels = [c.category_name for c in categories]
        category_counts = []
        for c in categories:
            c_count = sum(1 for t in all_tokens if t.service_category_id == c.id)
            category_counts.append(c_count)

        return {
            "total_generated": total_generated,
            "currently_waiting": currently_waiting,
            "currently_serving": currently_serving,
            "successfully_completed": successfully_completed,
            "skipped_cancelled": skipped_cancelled,
            "avg_wait_minutes": avg_wait_minutes,
            "avg_service_minutes": avg_service_minutes,
            "hourly_labels": hourly_labels,
            "hourly_counts": hourly_counts,
            "category_labels": category_labels,
            "category_counts": category_counts
        }
