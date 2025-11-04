from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import json

db = SQLAlchemy()

# Database Models
class User(UserMixin, db.Model):
    """
    Representation of an application user including authentication data, role, profile info, and relationships to domain entities (NGO, Volunteer, Donor) and messages.
    Parameters:
        - email (str): Primary contact and unique login identifier for the user.
        - role (str): User role, expected values include 'admin', 'ngo', 'volunteer', 'donor'.
    Processing Logic:
        - The role value determines which one-to-one related record (ngo, volunteer, donor) is expected to be populated.
        - Deleting a User cascades to the related NGO/Volunteer/Donor records due to 'all, delete-orphan' cascade.
        - is_verified and is_active are indexed booleans intended for fast filtering in queries.
        - sent_messages and received_messages are lazy/dynamic relationships using Message.sender_id and Message.receiver_id respectively.
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)  # admin, ngo, volunteer, donor
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20))
    profile_image = db.Column(db.String(200))
    is_verified = db.Column(db.Boolean, default=False, index=True)
    is_active = db.Column(db.Boolean, default=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    ngo = db.relationship('NGO', backref='user', uselist=False, cascade='all, delete-orphan')
    volunteer = db.relationship('Volunteer', backref='user', uselist=False, cascade='all, delete-orphan')
    donor = db.relationship('Donor', backref='user', uselist=False, cascade='all, delete-orphan')
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy='dynamic')
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy='dynamic')


class Donation(db.Model):
    """
    Represents a donation record linking a donor (optional) and an NGO, storing both on-chain and local-currency amounts.
    Parameters:
        - id (int): Primary key of the donation record.
        - donor_id (int | None): Foreign key to a Donor; nullable to support unregistered or anonymous donors.
        - ngo_id (int): Foreign key to the receiving NGO (required).
        - amount_inr (float | None): Donation amount in Indian Rupees, if available.
        - amount_crypto (float | None): Donation amount in cryptocurrency, if applicable.
        - currency (str | None): Token or currency code for the crypto amount (e.g., MATIC, ETH, USDT).
        - network (str | None): Blockchain network identifier (e.g., polygon-main, sepolia).
        - tx_hash (str): Transaction hash associated with the on-chain donation.
        - message (str | None): Optional message left by the donor.
        - anonymous (bool): Whether the donor requested anonymity; defaults to False.
        - status (str): Current donation status, defaults to 'pending' (expected: 'pending', 'confirmed', 'failed').
        - created_at (datetime): Timestamp (UTC) when the record was created.
    Processing Logic:
        - Uniqueness of (network, tx_hash) is enforced to avoid duplicate entries for the same on-chain transaction on a given network.
        - donor_id being nullable allows recording donations from unregistered users while anonymous flag controls identity exposure.
        - Use amount_crypto together with currency for on-chain amounts; amount_inr is a local-currency equivalent when available.
        - Default status is 'pending' and created_at uses UTC; external processes should update status to 'confirmed' or 'failed' after verification.
    """
    __tablename__ = 'donations'
    __table_args__ = (
        db.UniqueConstraint('network', 'tx_hash', name='uq_donations_network_tx'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('donors.id'), nullable=True, index=True)
    ngo_id = db.Column(db.Integer, db.ForeignKey('ngos.id'), nullable=False, index=True)
    amount_inr = db.Column(db.Float, nullable=True)
    amount_crypto = db.Column(db.Float, nullable=True)
    currency = db.Column(db.String(20), nullable=True)  # e.g., MATIC, ETH, USDT
    network = db.Column(db.String(50), nullable=True)   # e.g., polygon-amoy, sepolia
    tx_hash = db.Column(db.String(100), index=True)
    message = db.Column(db.Text)
    anonymous = db.Column(db.Boolean, default=False, index=True)
    status = db.Column(db.String(20), default='pending', index=True)  # pending, confirmed, failed
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    donor = db.relationship('Donor', backref='donations', foreign_keys=[donor_id])
    ngo = db.relationship('NGO', backref='donations', foreign_keys=[ngo_id])

class NGO(db.Model):
    """
    Represents a non-governmental organization (NGO) record with contact, classification, and related resources/events/projects.
    Parameters:
        - id (int): Primary key for the NGO record.
        - user_id (int): Foreign key referencing the owning user; required and indexed.
        - organization_name (str): Public name of the organization; required and indexed.
        - description (str): Free-text description of the organization.
        - mission (str): Mission statement or goals of the organization.
        - website (str): Official website URL.
        - address (str): Full postal address.
        - city (str): City where the organization is based; indexed.
        - state (str): State/region where the organization is based; indexed.
        - zip_code (str): Postal code.
        - email (str): Contact email address.
        - logo (str): URL or path to the organization's logo image.
        - category (str): Classification or sector of the NGO; indexed.
        - established_year (int): Year the organization was founded.
        - is_verified (bool): Verification flag (defaults to False); indexed.
        - created_at (datetime): Record creation timestamp (defaults to UTC now); indexed.
        - events (relationship): One-to-many relationship to Event objects (lazy dynamic).
        - resources (relationship): One-to-many relationship to Resource objects (lazy dynamic).
        - projects (relationship): One-to-many relationship to Project objects (lazy dynamic).
    Processing Logic:
        - Related Event/Resource/Project entries are cascaded on delete (all, delete-orphan).
        - Several lookup fields (user_id, organization_name, city, state, category, is_verified, created_at) are indexed for querying.
        - created_at is auto-set to datetime.utcnow when a record is created.
        - is_verified defaults to False and must be explicitly updated to mark an NGO as verified.
    """
    __tablename__ = 'ngos'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    organization_name = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.Text)
    mission = db.Column(db.Text)
    website = db.Column(db.String(200))
    address = db.Column(db.Text)
    city = db.Column(db.String(50), index=True)
    state = db.Column(db.String(50), index=True)
    zip_code = db.Column(db.String(10))
    email = db.Column(db.String(120))
    logo = db.Column(db.String(200))
    category = db.Column(db.String(50), index=True)
    established_year = db.Column(db.Integer)
    is_verified = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    events = db.relationship('Event', backref='ngo', lazy='dynamic', cascade='all, delete-orphan')
    resources = db.relationship('Resource', backref='ngo', lazy='dynamic', cascade='all, delete-orphan')
    projects = db.relationship('Project', backref='ngo', lazy='dynamic', cascade='all, delete-orphan')

class Volunteer(db.Model):
    """
    Represents a volunteer profile linked to a user, storing bio, skills, interests, availability, and aggregated metrics.
    Parameters:
        - user_id (int): Foreign key to the users table; required to associate the volunteer with a user.
        - bio (str): Free-text biography or description of the volunteer.
        - skills (str): JSON-encoded list of skills (e.g., '["first aid", "teaching"]').
        - interests (str): JSON-encoded list of interests (e.g., '["environment", "education"]').
        - availability (str): JSON-encoded availability mapping (e.g., '{"monday": ["9-12"]}').
        - total_hours (int): Cumulative volunteered hours (defaults to 0).
        - total_points (int): Aggregated points or reputation (defaults to 0).
        - created_at (datetime): Timestamp set to UTC now by default.
    Processing Logic:
        - skills, interests, and availability are stored as JSON strings; use get_skills_list/get_interests_list/get_availability_dict to obtain parsed Python structures.
        - If the JSON fields are empty or None, the getters return empty lists or an empty dict respectively.
        - bookings is a dynamic relationship that cascades deletes to associated Booking records.
        - Several fields (user_id, total_hours, total_points, created_at) are indexed to support efficient querying.
    """
    __tablename__ = 'volunteers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    bio = db.Column(db.Text)
    skills = db.Column(db.Text)  # JSON string of skills
    interests = db.Column(db.Text)  # JSON string of interests
    availability = db.Column(db.Text)  # JSON string of availability
    total_hours = db.Column(db.Integer, default=0, index=True)
    total_points = db.Column(db.Integer, default=0, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    bookings = db.relationship('Booking', backref='volunteer', lazy='dynamic', cascade='all, delete-orphan')
    
    def get_skills_list(self):
        """Get skills as a list"""
        if self.skills:
            return json.loads(self.skills)
        return []
    
    def get_interests_list(self):
        """Get interests as a list"""
        if self.interests:
            return json.loads(self.interests)
        return []
    
    def get_availability_dict(self):
        """Get availability as a dictionary"""
        if self.availability:
            return json.loads(self.availability)
        return {}

class Donor(db.Model):
    """
    Represents a donor record associated with a user, including optional company info and JSON-serialized donation history and preferences.
    Parameters:
        - id (int): Primary key for the donor (auto-generated).
        - user_id (int): Required foreign key referencing users.id.
        - company_name (str): Optional company name for the donor.
        - donation_history (str): Optional JSON string storing a list of past donations.
        - preferences (str): Optional JSON string storing donor preferences.
        - created_at (datetime): Timestamp when the record was created (auto-set).
    Processing Logic:
        - donation_history and preferences are stored as JSON strings; use get_donation_history() and get_preferences() to obtain parsed Python objects.
        - get_donation_history() returns an empty list if donation_history is empty or null.
        - get_preferences() returns an empty dict if preferences is empty or null.
        - user_id is required and created_at is automatically set and indexed for query performance.
    """
    __tablename__ = 'donors'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    company_name = db.Column(db.String(100))
    donation_history = db.Column(db.Text)  # JSON string
    preferences = db.Column(db.Text)  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def get_donation_history(self):
        """Get donation history as a list"""
        if self.donation_history:
            return json.loads(self.donation_history)
        return []
    
    def get_preferences(self):
        """Get preferences as a dictionary"""
        if self.preferences:
            return json.loads(self.preferences)
        return {}

class Event(db.Model):
    """
    Representation of an event organized by an NGO, including scheduling, capacity, and related bookings/time slots.
    Parameters:
        - ngo_id (int): Foreign key referencing the organizing NGO (required).
        - title (str): Event title (required).
        - description (str): Detailed description of the event (optional).
        - location (str): Human-readable location or address (optional).
        - start_date (datetime): Event start timestamp (required).
        - end_date (datetime): Event end timestamp (required).
        - max_volunteers (int): Maximum number of volunteers allowed (optional).
        - required_skills (list): List of skill identifiers or names required (optional; persisted as a JSON string).
        - category (str): Event category or type (optional).
        - image (str): URL or path to an event image (optional).
        - status (str): Current lifecycle state, defaults to 'active' (e.g., 'active', 'completed', 'cancelled').
        - is_active (bool): Soft-active flag to include/exclude the event from standard queries (default True).
        - created_at (datetime): Creation timestamp (auto-set).
        - updated_at (datetime): Last update timestamp (auto-updated).
    Processing Logic:
        - required_skills is stored as a JSON string in the DB; use get_required_skills() to retrieve it as a Python list.
        - time_slots and bookings are related collections configured with cascading delete-orphan to remove dependent records when an event is deleted.
        - created_at and updated_at are automatically managed using UTC timestamps on creation and update.
        - start_date, end_date, title, category, status, and created_at are indexed to optimize common queries and filtering.
    """
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    ngo_id = db.Column(db.Integer, db.ForeignKey('ngos.id'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.Text)
    location = db.Column(db.String(200))
    start_date = db.Column(db.DateTime, nullable=False, index=True)
    end_date = db.Column(db.DateTime, nullable=False, index=True)
    max_volunteers = db.Column(db.Integer)
    required_skills = db.Column(db.Text)  # JSON string
    category = db.Column(db.String(50), index=True)
    image = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active', index=True)  # active, completed, cancelled
    is_active = db.Column(db.Boolean, default=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    time_slots = db.relationship('TimeSlot', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    bookings = db.relationship('Booking', backref='event', lazy='dynamic', cascade='all, delete-orphan')
    
    def get_required_skills(self):
        """Get required skills as a list"""
        if self.required_skills:
            return json.loads(self.required_skills)
        return []

class TimeSlot(db.Model):
    """
    Represents an event time slot with start/end times, volunteer capacity, availability, and related bookings.
    Parameters:
        - id (int): Primary key identifier for the time slot record.
        - event_id (int): Foreign key referencing the associated Event.
        - start_time (datetime): Start timestamp for the slot.
        - end_time (datetime): End timestamp for the slot.
        - max_volunteers (int): Maximum allowed volunteers for this slot (defaults to 1).
        - current_volunteers (int): Currently assigned volunteers (defaults to 0).
        - is_available (bool): Flag indicating whether the slot is open for booking (defaults to True).
        - created_at (datetime): Timestamp when the slot was created (UTC).
        - bookings (relationship): Related Booking records (one-to-many, dynamic relationship).
    Processing Logic:
        - current_volunteers should not exceed max_volunteers; availability is typically updated when counts change.
        - start_time must be earlier than end_time and should be validated at the application level.
        - Deleting a TimeSlot will remove its related bookings due to cascade='all, delete-orphan'.
        - bookings is a dynamic relationship intended for query-oriented access rather than eager loading.
    """
    __tablename__ = 'time_slots'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False, index=True)
    start_time = db.Column(db.DateTime, nullable=False, index=True)
    end_time = db.Column(db.DateTime, nullable=False, index=True)
    max_volunteers = db.Column(db.Integer, default=1)
    current_volunteers = db.Column(db.Integer, default=0)
    is_available = db.Column(db.Boolean, default=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    bookings = db.relationship('Booking', backref='time_slot', lazy='dynamic', cascade='all, delete-orphan')

class Booking(db.Model):
    """
    Represents a booking linking a volunteer to a specific event time slot, tracking attendance, hours, credits, points, and lifecycle status.
    Parameters:
        - id (int): Primary key of the booking record.
        - volunteer_id (int): ID of the volunteer associated with this booking.
        - time_slot_id (int): ID of the time slot reserved for the volunteer.
        - event_id (int): ID of the event the booking belongs to.
        - status (str): Booking lifecycle state (default 'confirmed'; common values: 'confirmed', 'completed', 'cancelled').
        - hours_worked (float): Actual hours recorded for the booking (defaults to 0).
        - hours_credited (float): Hours counted toward certificates or official credit (defaults to 0).
        - points_earned (int): Points awarded for the booking (defaults to 0).
        - created_at (datetime): Timestamp when the booking was created (defaults to UTC now).
        - check_in_at (datetime): Timestamp when the volunteer checked in, if any.
        - check_out_at (datetime): Timestamp when the volunteer checked out, if any.
        - attendance_status (str): Attendance state (default 'pending'; common values: 'pending', 'present', 'absent').
    Processing Logic:
        - status and attendance_status use small enumerated strings and are indexed for fast querying by state.
        - created_at defaults to UTC to avoid timezone ambiguity in records.
        - hours_credited is a separate field from hours_worked specifically to support certificate generation and reporting.
        - check_in_at/check_out_at plus business logic (outside this model) are typically used to compute or validate hours_worked.
    """
    __tablename__ = 'bookings'
    
    id = db.Column(db.Integer, primary_key=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('volunteers.id'), nullable=False, index=True)
    time_slot_id = db.Column(db.Integer, db.ForeignKey('time_slots.id'), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False, index=True)
    status = db.Column(db.String(20), default='confirmed', index=True)  # confirmed, completed, cancelled
    hours_worked = db.Column(db.Float, default=0)
    hours_credited = db.Column(db.Float, default=0)  # Added for certificate generation
    points_earned = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    # Attendance fields
    check_in_at = db.Column(db.DateTime, index=True)
    check_out_at = db.Column(db.DateTime, index=True)
    attendance_status = db.Column(db.String(20), default='pending', index=True)  # pending, present, absent


class AttendanceToken(db.Model):
    """
    AttendanceToken represents a time-limited, unique token used to record or verify attendance for an event organized by a specific NGO.
    Parameters:
        - id (int): Primary key identifier.
        - ngo_id (int): Foreign key to the NGO that issued the token.
        - event_id (int): Foreign key to the associated event.
        - time_slot_id (int | None): Optional foreign key to a specific time slot; None if token applies to the whole event.
        - token (str): Globally unique token string used for attendance validation.
        - expires_at (datetime): UTC datetime after which the token is no longer valid.
        - created_at (datetime): UTC datetime when the token was created (defaults to now).
        - is_active (bool): Flag indicating whether the token is currently active (soft deactivation).
    Processing Logic:
        - A token is valid only while is_active is True and the current time is before expires_at.
        - Tokens are unique and intended for attendance validation within the associated NGO/event context.
        - created_at uses datetime.utcnow to record creation time in UTC.
        - Nullable time_slot_id allows tokens to target either a specific time slot or the entire event.
    """
    __tablename__ = 'attendance_tokens'
    id = db.Column(db.Integer, primary_key=True)
    ngo_id = db.Column(db.Integer, db.ForeignKey('ngos.id'), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False, index=True)
    time_slot_id = db.Column(db.Integer, db.ForeignKey('time_slots.id'), nullable=True, index=True)
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    is_active = db.Column(db.Boolean, default=True, index=True)

class Message(db.Model):
    """
    Represents a persisted message between two users stored in the messages table.
    Parameters:
        - sender_id (int): ID of the user who sent the message (foreign key to users.id).
        - receiver_id (int): ID of the user who receives the message (foreign key to users.id).
    Processing Logic:
        - created_at is set to the current UTC time by default when the record is created.
        - is_read defaults to False, indicating the message is unread unless changed.
        - sender_id, receiver_id, is_read, and created_at are indexed to speed common queries.
        - content is required (non-nullable) and stored as a text column.
    """
    __tablename__ = 'messages'
    
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

class Resource(db.Model):
    """
    Represents a resource belonging to an NGO, such as a document or uploaded file.
    Parameters:
        - id (int): Primary key, autogenerated by the database.
        - ngo_id (int): Foreign key referencing the owning NGO (ngos.id), required.
        - title (str): Short, indexed title of the resource (max 100 chars), required.
        - description (str): Optional longer description of the resource.
        - file_path (str): Optional path or URL to the stored file.
        - file_type (str): Optional MIME type or descriptor for the file.
        - is_public (bool): Visibility flag; defaults to True.
        - created_at (datetime): Creation timestamp; defaults to current UTC time.
    Processing Logic:
        - created_at and is_public are populated with defaults at insertion (UTC now and True).
        - ngo_id enforces referential integrity via a foreign key to the ngos table.
        - ngo_id, title, is_public, and created_at are indexed to optimize common queries.
        - file_path/file_type are nullable and only used when the resource has an associated file.
    """
    __tablename__ = 'resources'
    
    id = db.Column(db.Integer, primary_key=True)
    ngo_id = db.Column(db.Integer, db.ForeignKey('ngos.id'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.Text)
    file_path = db.Column(db.String(200))
    file_type = db.Column(db.String(50))
    is_public = db.Column(db.Boolean, default=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

class Project(db.Model):
    """
    Represents a project owned by an NGO and persisted in the 'projects' database table.
    Parameters:
        - id (int): Primary key, auto-generated identifier for the project record.
        - ngo_id (int): Foreign key referencing the owning NGO's id; required.
        - title (str): Project title (max 100 chars), used as a primary human-readable identifier.
        - description (str): Optional detailed description of the project.
        - status (str): Current project state (e.g., 'active', 'completed', 'on-hold'); defaults to 'active'.
        - start_date (datetime): Optional timestamp when the project starts.
        - end_date (datetime): Optional timestamp when the project ends.
    Processing Logic:
        - Instances correspond directly to rows in the 'projects' table via SQLAlchemy ORM.
        - Several columns (ngo_id, title, status, start_date, end_date) are indexed to optimize common queries and filters.
        - The ngo_id foreign key enforces referential integrity with the ngos table.
        - status defaults to 'active' when not explicitly provided.
    """
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    ngo_id = db.Column(db.Integer, db.ForeignKey('ngos.id'), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='active', index=True)  # active, completed, on-hold
    start_date = db.Column(db.DateTime, index=True)
    end_date = db.Column(db.DateTime, index=True)

class AdminAuditLog(db.Model):
    """
    Audit record model capturing administrative actions performed in the system.
    Parameters:
        - admin_user_id (int): ID of the admin user who performed the action (required).
        - action (str): Short action name (e.g., 'create', 'update', 'delete').
        - resource_type (str): Type of resource affected (e.g., 'user', 'ngo', 'event').
        - resource_id (int): Optional primary key of the affected resource.
        - action_details (str): Optional JSON string with additional details about the action.
        - ip_address (str): Optional IP address from which the action originated.
        - user_agent (str): Optional user agent string of the client.
        - timestamp (datetime): When the audit entry was recorded; defaults to UTC now.
        - success (bool): Whether the action completed successfully; defaults to True.
        - error_message (str): Optional error message when success is False.
    Processing Logic:
        - action_details is stored as a JSON string; serialize/deserialize outside the model.
        - resource_type is an identifier string, used together with resource_id to locate the affected entity.
        - timestamp and several columns are indexed to support efficient querying and filtering.
        - admin_user relationship provides a backref 'audit_logs' on the User model for reverse lookup.
    """
    __tablename__ = 'admin_audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    admin_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    action = db.Column(db.String(100), nullable=False, index=True)
    resource_type = db.Column(db.String(50), nullable=False, index=True)  # user, ngo, event, etc.
    resource_id = db.Column(db.Integer, index=True)
    action_details = db.Column(db.Text)  # JSON string with additional details
    ip_address = db.Column(db.String(45), index=True)
    user_agent = db.Column(db.String(500))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    success = db.Column(db.Boolean, default=True, index=True)
    error_message = db.Column(db.Text)
    
    # Relationships
    admin_user = db.relationship('User', backref='audit_logs', foreign_keys=[admin_user_id])

class AdminRole(db.Model):
    """
    Represents an administrative role with metadata and a JSON-encoded permission set.
    Parameters:
        - id (int): Database primary key for the role (auto-assigned).
        - name (str): Unique, indexed role name (required).
        - description (str): Optional human-readable description of the role.
        - permissions (str): JSON-encoded string of permission keys to boolean values.
        - is_active (bool): Whether the role is active (defaults to True).
        - created_at (datetime): Timestamp when the role was created (defaults to UTC now).
    Processing Logic:
        - permissions is stored as a JSON string; get_permissions() returns it as a dict.
        - get_permissions() returns an empty dict when permissions is null/empty.
        - has_permission(permission) looks up the permission key and returns False if missing.
        - name is unique and indexed; is_active and created_at are also indexed for queries.
    """
    __tablename__ = 'admin_roles'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False, index=True)
    description = db.Column(db.Text)
    permissions = db.Column(db.Text)  # JSON string of permissions
    is_active = db.Column(db.Boolean, default=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def get_permissions(self):
        """Get permissions as a dictionary"""
        if self.permissions:
            return json.loads(self.permissions)
        return {}
    
    def has_permission(self, permission):
        """Check if role has specific permission"""
        permissions = self.get_permissions()
        return permissions.get(permission, False)

class AdminUserRole(db.Model):
    """
    Represents an administrative role assigned to a user, tracking who assigned it, timing, and status.
    Parameters:
        - id (int): Primary key, auto-generated.
        - user_id (int): ID of the user who holds the admin role.
        - role_id (int): ID of the admin role assigned to the user.
        - assigned_by (int | None): ID of the user who performed the assignment; optional.
        - assigned_at (datetime | None): Timestamp when the role was assigned; defaults to UTC now.
        - expires_at (datetime | None): Optional expiration timestamp for the assignment.
        - is_active (bool): Whether the assignment is currently active; defaults to True.
        - progress (int): Completion/progress percentage related to the role assignment; defaults to 0.
        - created_at (datetime): Timestamp when the record was created; defaults to UTC now.
    Processing Logic:
        - Defaults for assigned_at and created_at use UTC timestamps set at insert time.
        - expires_at is stored but expiration enforcement (e.g., automatic deactivation) must be handled elsewhere.
        - Relationships expose user, role, and assigned_by_user via SQLAlchemy backrefs for easy access.
        - progress is a stored percentage value but not validated in-model (range checks should be applied externally).
    """
    __tablename__ = 'admin_user_roles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    role_id = db.Column(db.Integer, db.ForeignKey('admin_roles.id'), nullable=False, index=True)
    assigned_by = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    expires_at = db.Column(db.DateTime, index=True)  # Optional expiration
    is_active = db.Column(db.Boolean, default=True, index=True)
    
    # Relationships
    user = db.relationship('User', backref='admin_roles', foreign_keys=[user_id])
    role = db.relationship('AdminRole', backref='user_assignments', foreign_keys=[role_id])
    assigned_by_user = db.relationship('User', foreign_keys=[assigned_by])
    progress = db.Column(db.Integer, default=0)  # percentage
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
