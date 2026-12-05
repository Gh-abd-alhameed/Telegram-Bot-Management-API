from sqlalchemy import (
    String,
    Text,
    Integer,
    Boolean,
    ForeignKey,
    Table,
    Column,
    BigInteger,
    SmallInteger,
    DateTime,
    CheckConstraint,
    func,
    text,
    JSON,
    ARRAY,
    Index,
    UniqueConstraint,
)
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column, relationship
from models.base import Base

from datetime import datetime


# ──────────────────────────────────────────────────────────────
# ORM Models (in alphabetical order by table name)
# ──────────────────────────────────────────────────────────────


class Scope(Base):
    __tablename__ = "scopes"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Protected scopes can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    users: Mapped[list["User"]] = relationship(
        "User", back_populates="scope", passive_deletes=True
    )
    admins: Mapped[list["Admin"]] = relationship(
        "Admin", back_populates="scope", passive_deletes=True
    )
    documents: Mapped[list["AiTrainingDatasets"]] = relationship(
        "AiTrainingDatasets", back_populates="scope", passive_deletes=True
    )


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Protected departments can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    users: Mapped[list["User"]] = relationship(
        "User", back_populates="department", passive_deletes=True
    )
    admins: Mapped[list["Admin"]] = relationship(
        "Admin", back_populates="department", passive_deletes=True
    )
    documents: Mapped[list["AiTrainingDatasets"]] = relationship(
        "AiTrainingDatasets", back_populates="department", passive_deletes=True
    )


user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


admin_roles = Table(
    "admin_roles",
    Base.metadata,
    Column("admin_id", ForeignKey("admins.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "permission_id",
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    role_key: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )  # 'HR_MGR', 'VOLUNTEER', 'BRANCH_DIR'
    role_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )  #'HR Manager', 'Volunteer', 'Branch Director'
    # System rows are frozen for everybody: no update, no delete, no
    # permission link/unlink through the API. Only the seed creates them.
    is_system: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    # Protected rows can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    applies_to: Mapped[str] = mapped_column(
        # 'admin', 'user', or 'both'. Stored as plain text and validated by
        # the API layer through `core.enums.RoleAppliesTo`.
        String(20),
        default="both",
        server_default="both",
        nullable=False,
    )
    users: Mapped[list["User"]] = relationship(
        "User", secondary=user_roles, back_populates="roles"
    )
    admins: Mapped[list["Admin"]] = relationship(
        "Admin", secondary=admin_roles, back_populates="roles"
    )
    permissions: Mapped[list["Permission"]] = relationship(
        "Permission", secondary=role_permissions, back_populates="roles"
    )


api_key_role_permissions = Table(
    "api_key_role_permissions",
    Base.metadata,
    Column(
        "api_key_role_id",
        ForeignKey("api_key_roles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "permission_id",
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    group_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    backend_code: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True, unique=True
    )
    roles: Mapped[list["Role"]] = relationship(
        "Role", secondary=role_permissions, back_populates="permissions"
    )
    api_key_roles: Mapped[list["ApiKeyRole"]] = relationship(
        "ApiKeyRole", secondary=api_key_role_permissions, back_populates="permissions"
    )


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    username: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True, unique=True
    )
    email: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True, unique=True
    )
    password: Mapped[str] = mapped_column(
        Text, nullable=False
    )  # Stores hashed password
    department_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("departments.id", ondelete="RESTRICT"),
    )  # Department the admin belongs to
    scope_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("scopes.id", ondelete="RESTRICT")
    )  # Scope/branch the admin belongs to
    is_headquarter: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )  # Does this account belong to HQ (sees everything)?
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    # A protected end user is frozen: even the owner cannot edit the profile,
    # the password or the owned resources. Only a system account may.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="users",
    )
    scope: Mapped["Scope"] = relationship(
        "Scope",
        back_populates="users",
    )
    roles: Mapped[list["Role"]] = relationship(
        "Role", secondary=user_roles, back_populates="users"
    )
    # passive_deletes=True keeps the database in charge of the declared
    # lifecycle (CASCADE for api keys, RESTRICT for datasets).
    api_keys: Mapped[list["ApiKey"]] = relationship(
        "ApiKey", back_populates="user", passive_deletes=True
    )
    datasets: Mapped[list["AiTrainingDatasets"]] = relationship(
        "AiTrainingDatasets", back_populates="user", passive_deletes=True
    )  # Training data added by this user


class Admin(Base):
    """A dashboard account.

    Admins and end users are deliberately different tables: a JWT issued for
    one table can never authenticate against the other, even when the numeric
    ids collide.
    """

    __tablename__ = "admins"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    username: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True, unique=True
    )
    email: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True, unique=True
    )
    password: Mapped[str] = mapped_column(Text, nullable=False)
    department_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("departments.id", ondelete="RESTRICT"),
    )
    scope_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("scopes.id", ondelete="RESTRICT")
    )
    is_headquarter: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    # The system account (is_system) is created by the seed only. Its rows
    # are frozen through the API except for its own name/email/password.
    is_system: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    # A protected admin account can only be edited or deleted by a system
    # account - not by the owner and not by any other admin.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="admins",
    )
    scope: Mapped["Scope"] = relationship(
        "Scope",
        back_populates="admins",
    )
    roles: Mapped[list["Role"]] = relationship(
        "Role", secondary=admin_roles, back_populates="admins"
    )
    datasets: Mapped[list["AiTrainingDatasets"]] = relationship(
        "AiTrainingDatasets", back_populates="admin", passive_deletes=True
    )
    telegram_bots: Mapped[list["TelegramBot"]] = relationship(
        "TelegramBot", back_populates="admin", passive_deletes=True
    )


api_key_roles_assoc = Table(
    "api_key_roles_assoc",
    Base.metadata,
    Column(
        "api_key_id", ForeignKey("api_keys.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "role_id", ForeignKey("api_key_roles.id", ondelete="CASCADE"), primary_key=True
    ),
)


class ApiKeyRole(Base):
    __tablename__ = "api_key_roles"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    role_key: Mapped[str] = mapped_column(
        String(50), unique=True, index=True, nullable=False
    )
    role_name: Mapped[str] = mapped_column(String(150), nullable=False)
    # System rows are frozen for everybody: no update, no delete, no
    # permission link/unlink through the API.
    is_system: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    # Protected rows can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    api_keys: Mapped[list["ApiKey"]] = relationship(
        "ApiKey", secondary=api_key_roles_assoc, back_populates="roles"
    )
    permissions: Mapped[list["Permission"]] = relationship(
        "Permission", secondary=api_key_role_permissions, back_populates="api_key_roles"
    )


class ApiKey(Base):
    __tablename__ = "api_keys"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(
        String(100), default="Default Key", server_default="Default Key"
    )
    key_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    # The moment the key stops working. NULL means the key never expires.
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    # A protected API key can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="api_keys")
    roles: Mapped[list["ApiKeyRole"]] = relationship(
        "ApiKeyRole", secondary=api_key_roles_assoc, back_populates="api_keys"
    )


class Session(Base):
    """A logged-in session that can be refreshed and revoked.

    The access token is a stateless JWT, so it cannot be withdrawn. The
    session row is the stateful half: it holds the digest of the refresh
    token, the moment the session expires and the moment it was revoked.

    A session belongs to exactly one principal, and the principal is either
    a dashboard account or an end user. The two live in different tables
    with independent id sequences, so the owner is recorded the same way
    the dataset owner is: one foreign key and a check that exactly one of
    them is set.
    """

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    admin_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("admins.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # The digest of the refresh token. The token itself is never stored.
    refresh_token_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "(admin_id IS NOT NULL AND user_id IS NULL) OR "
            "(admin_id IS NULL AND user_id IS NOT NULL)",
            name="ck_sessions_exactly_one_owner",
        ),
    )


# --- Many-to-Many Association Table for Categories and Datasets ---
category_datasets_assoc = Table(
    "category_datasets_assoc",
    Base.metadata,
    Column(
        "category_id", ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "dataset_id",
        ForeignKey("ai_training_datasets.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Protected categories can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # Bidirectional relationship to AiTrainingDatasets
    datasets: Mapped[list["AiTrainingDatasets"]] = relationship(
        "AiTrainingDatasets",
        secondary=category_datasets_assoc,
        back_populates="categories",
    )


class AiTrainingDatasets(Base):
    __tablename__ = "ai_training_datasets"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    data_source_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # 'news', 'document_pdf', 'legal_article', 'faq'
    source: Mapped[str] = mapped_column(Text, nullable=False)
    source_url_or_path: Mapped[str] = mapped_column(
        Text
    )  # Original file path or book link
    title: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_vector: Mapped[any] = mapped_column(Vector(1024), nullable=True)
    doc_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # "text file", "word file"
    year: Mapped[int] = mapped_column(
        Integer, server_default=text("EXTRACT(YEAR FROM CURRENT_DATE)")
    )
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    page: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    parent_document_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("ai_training_datasets.id", ondelete="CASCADE"),
        nullable=True,
    )
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )  # Owner when a regular user added the document
    admin_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("admins.id", ondelete="RESTRICT"), nullable=True
    )  # Creator when an admin added the document
    scope_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("scopes.id", ondelete="RESTRICT"), nullable=False
    )
    department_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    is_verified_for_training: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    # A protected dataset is frozen: only a system account may edit or delete
    # it, even when the owner requests the change.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    department_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=True)
    scope_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=True)
    quality_score: Mapped[SmallInteger] = mapped_column(
        SmallInteger, default=1, server_default="1", nullable=False
    )  # Quality rating from 1 to 5
    processing_status: Mapped[SmallInteger] = mapped_column(
        SmallInteger, default=0, server_default="0"
    )  # 0_pending 1_success 2_failed
    scope: Mapped["Scope"] = relationship("Scope", back_populates="documents")
    department: Mapped["Department"] = relationship(
        "Department", back_populates="documents"
    )
    user: Mapped["User | None"] = relationship("User", back_populates="datasets")
    admin: Mapped["Admin | None"] = relationship("Admin", back_populates="datasets")
    parent_document: Mapped["AiTrainingDatasets"] = relationship(
        "AiTrainingDatasets", remote_side=[id], back_populates="chunks"
    )
    chunks: Mapped[list["AiTrainingDatasets"]] = relationship(
        "AiTrainingDatasets",
        back_populates="parent_document",
        cascade="all, delete-orphan",
    )

    # Bidirectional relationship to Category (Many-to-Many)
    categories: Mapped[list["Category"]] = relationship(
        "Category", secondary=category_datasets_assoc, back_populates="datasets"
    )

    __table_args__ = (
        CheckConstraint(
            "(user_id IS NULL) <> (admin_id IS NULL)",
            name="ck_ai_training_datasets_exactly_one_owner",
        ),
        # The HNSW index was created directly by the vector migration.
        # Declaring it here keeps the ORM metadata in sync with the
        # database (``test_no_pending_schema_changes``).
        Index(
            "idx_ai_training_datasets_content_vector",
            "content_vector",
            postgresql_using="hnsw",
            postgresql_ops={"content_vector": "vector_cosine_ops"},
        ),
    )


class AiServer(Base):
    __tablename__ = "ai_servers"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    # اسم تعريفي للمخدم، مثلاً: "Local vLLM Server" أو "Main OpenAI Account"
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # نوع المزود: 'openai_compatible', 'ollama', 'vllm', 'azure_openai'
    provider_type: Mapped[str] = mapped_column(
        String(50), default="openai_compatible", nullable=False
    )

    # الرابط الأساسي للـ API، مثل: "http://192.168.1.50:8000/v1" أو "https://api.openai.com/v1"
    base_url: Mapped[str] = mapped_column(Text, nullable=False)

    # مفتاح الـ API المشفر أو السري للمخدم (يمكن تركه فارغاً للسيرفرات المحلية التي لا تطلب auth)
    api_key: Mapped[str | None] = mapped_column(Text, nullable=True)

    # حالة المخدم: هل هو قيد التشغيل ومتاح للاستخدام؟
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # مهلة الانتظار بالثواني (Timeout)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    # أولوية المخدم (تفيد في حال أردت عمل Load Balancing أو Failover)
    priority: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)

    # Protected servers can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # علاقة مع الموديلات التابعة لهذا المخدم
    models: Mapped[list["AiModel"]] = relationship(
        "AiModel", back_populates="server", cascade="all, delete-orphan"
    )


class AiModel(Base):
    __tablename__ = "ai_models"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    # المعرف الذي سيطلبه المستخدم ومتوافق مع OpenAI، مثلاً: "gpt-4o" أو "meta-llama/Llama-3-8B"
    model_identifier: Mapped[str] = mapped_column(
        String(150), unique=True, index=True, nullable=False
    )

    # الاسم الفعلي للموديل على السيرفر المستهدف (في حال كان مختلفاً عن الاسم المعروض)
    backend_model_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # ربط الموديل بالمخدم المخصص له
    server_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("ai_servers.id", ondelete="CASCADE"), nullable=False
    )

    # هل الموديل مخصص للـ Chat أم الـ Embeddings أم الاثنين؟ ('chat', 'embeddings', 'both')
    model_capability: Mapped[str] = mapped_column(
        String(50), default="chat", nullable=False
    )

    # أقصى حد للتوكنز (Context Window)
    max_context_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # هل الموديل متاح للمستخدمين؟
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # الجهة المالكة للموديل لعرضها في قائمة OpenAI (owner: "openai", "system", "vllm")
    owned_by: Mapped[str] = mapped_column(String(50), default="custom", nullable=False)

    # Protected models can only be modified or deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    # العلاقة مع المخدم
    server: Mapped["AiServer"] = relationship("AiServer", back_populates="models")


class TelegramBot(Base):
    __tablename__ = "telegram_bots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    bot_username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bot_token: Mapped[str] = mapped_column(Text, unique=True, nullable=False)

    # التمييز الجوهري بين البوتين
    bot_type: Mapped[str] = mapped_column(
        # Plain text: the allowed values are defined by `core.enums` and
        # validated by the API layer.
        String(50),
        default="system",
        server_default="system",
        nullable=False,
        index=True,
    )

    # إذا كان user_bot: يرتبط بالمستخدم المالك إجبارياً
    # إذا كان system_bot: يكون admin_id هو المشرف الذي أضاف البوت
    user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    admin_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("admins.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    # مفتاح الـ API المستخدم في التحقق من الصلاحيات واستهلاك الـ AI
    api_key_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("api_keys.id", ondelete="SET NULL"),
        nullable=True,
    )

    # للبوتات المخصصة لأقسام معينة في النظام
    department_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
    )

    # إعدادات الـ Webhook
    webhook_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    webhook_secret_token: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )

    # Protected chats can only be deleted by a system account.
    # Protected bots are frozen: only a system account may edit or delete
    # them, even when the owner requests the change.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # relations
    user: Mapped["User | None"] = relationship("User")
    admin: Mapped["Admin | None"] = relationship(
        "Admin", back_populates="telegram_bots"
    )
    api_key: Mapped["ApiKey | None"] = relationship("ApiKey")
    department: Mapped["Department | None"] = relationship("Department")
    chats: Mapped[list["TelegramChat"]] = relationship(
        "TelegramChat", back_populates="bot", cascade="all, delete-orphan"
    )

    __table_args__ = (
        # A system bot must not be attached to an end user; a user bot must
        # have a user and must not be attached to an admin. A legacy system
        # bot may have no recorded admin, but every new one is created with
        # the admin that registered it.
        CheckConstraint(
            "(bot_type = 'system' AND user_id IS NULL) OR "
            "(bot_type = 'user' AND user_id IS NOT NULL AND admin_id IS NULL)",
            name="ck_telegram_bots_owner_matches_type",
        ),
    )


class TelegramChat(Base):
    __tablename__ = "telegram_chats"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    # تابع لأي بوت
    bot_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("telegram_bots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # معرف المحادثة الأصلي في تيليجرام
    telegram_chat_id: Mapped[int] = mapped_column(
        BigInteger, index=True, nullable=False
    )
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(150), nullable=True)

    # ربط المحادثة بمستخدم داخل النظام (في حال قام بتسجيل دخوله)
    user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Protected chats can only be deleted by a system account.
    is_protected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    bot: Mapped["TelegramBot"] = relationship("TelegramBot", back_populates="chats")
    user: Mapped["User | None"] = relationship("User")
    __table_args__ = (
        UniqueConstraint("bot_id", "telegram_chat_id", name="uq_bot_chat"),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    actor_type: Mapped[str | None] = mapped_column(String(10), nullable=True)
    actor_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    target_resource: Mapped[str | None] = mapped_column(String(50), nullable=True)
    target_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    changes: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_code: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "(actor_type IS NULL AND actor_id IS NULL) OR "
            "(actor_type = 'admin' AND actor_id IS NOT NULL) OR "
            "(actor_type = 'user' AND actor_id IS NOT NULL)",
            name="ck_audit_logs_actor_valid",
        ),
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_actor_id", "actor_id"),
        Index("ix_audit_logs_target_resource", "target_resource"),
        Index("idx_audit_logs_action_created", "action", "created_at"),
    )
