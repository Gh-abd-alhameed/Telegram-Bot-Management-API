-- ============================================================
-- db.sql — كل مخطط قاعدة البيانات (PostgreSQL 17)
-- مشروع: Telegram Bot Management API
-- تم توليده تلقائياً من SQLAlchemy ORM (models/reference.py)
-- لا يُستَخدم للتعديل المباشر على قواعد التطوير/الإنتاج؛
-- Alembic هي آلية التغيير الوحيدة في هذا المشروع.
-- ============================================================

-- الإضافات المطلوبة للمشروع
CREATE EXTENSION IF NOT EXISTS vector;

-- جدولة: ai_servers

CREATE TABLE ai_servers (
	id BIGSERIAL NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	provider_type VARCHAR(50) NOT NULL, 
	base_url TEXT NOT NULL, 
	api_key TEXT, 
	is_active BOOLEAN NOT NULL, 
	timeout_seconds INTEGER NOT NULL, 
	priority SMALLINT NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id)
)

;

-- جدولة: api_key_roles

CREATE TABLE api_key_roles (
	id BIGSERIAL NOT NULL, 
	role_key VARCHAR(50) NOT NULL, 
	role_name VARCHAR(150) NOT NULL, 
	is_system BOOLEAN DEFAULT 'false' NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id)
)

;

-- جدولة: audit_logs

CREATE TABLE audit_logs (
	id BIGSERIAL NOT NULL, 
	actor_type VARCHAR(10), 
	actor_id BIGINT, 
	action VARCHAR(50) NOT NULL, 
	target_resource VARCHAR(50), 
	target_id BIGINT, 
	changes JSON, 
	ip_address VARCHAR(45), 
	user_agent TEXT, 
	status_code SMALLINT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_audit_logs_actor_valid CHECK ((actor_type IS NULL AND actor_id IS NULL) OR (actor_type = 'admin' AND actor_id IS NOT NULL) OR (actor_type = 'user' AND actor_id IS NOT NULL))
)

;

-- جدولة: categories

CREATE TABLE categories (
	id BIGSERIAL NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id)
)

;

-- جدولة: departments

CREATE TABLE departments (
	id BIGSERIAL NOT NULL, 
	code VARCHAR(50) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	note TEXT, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id)
)

;

-- جدولة: permissions

CREATE TABLE permissions (
	id BIGSERIAL NOT NULL, 
	group_name VARCHAR(150) NOT NULL, 
	display_name VARCHAR(150) NOT NULL, 
	backend_code VARCHAR(150) NOT NULL, 
	PRIMARY KEY (id)
)

;

-- جدولة: roles

CREATE TABLE roles (
	id BIGSERIAL NOT NULL, 
	role_key VARCHAR(50) NOT NULL, 
	role_name VARCHAR(150) NOT NULL, 
	is_system BOOLEAN DEFAULT 'false' NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	applies_to VARCHAR(20) DEFAULT 'both' NOT NULL, 
	PRIMARY KEY (id)
)

;

-- جدولة: scopes

CREATE TABLE scopes (
	id BIGSERIAL NOT NULL, 
	code VARCHAR(50) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id)
)

;

-- جدولة: admins

CREATE TABLE admins (
	id BIGSERIAL NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	username VARCHAR(150) NOT NULL, 
	email VARCHAR(150) NOT NULL, 
	password TEXT NOT NULL, 
	department_id BIGINT, 
	scope_id BIGINT, 
	is_headquarter BOOLEAN DEFAULT 'false' NOT NULL, 
	is_active BOOLEAN DEFAULT 'false' NOT NULL, 
	is_system BOOLEAN DEFAULT 'false' NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(department_id) REFERENCES departments (id) ON DELETE RESTRICT, 
	FOREIGN KEY(scope_id) REFERENCES scopes (id) ON DELETE RESTRICT
)

;

-- جدولة: ai_models

CREATE TABLE ai_models (
	id BIGSERIAL NOT NULL, 
	model_identifier VARCHAR(150) NOT NULL, 
	backend_model_name VARCHAR(150) NOT NULL, 
	server_id BIGINT NOT NULL, 
	model_capability VARCHAR(50) NOT NULL, 
	max_context_tokens INTEGER, 
	is_enabled BOOLEAN NOT NULL, 
	owned_by VARCHAR(50) NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(server_id) REFERENCES ai_servers (id) ON DELETE CASCADE
)

;

-- جدولة: api_key_role_permissions

CREATE TABLE api_key_role_permissions (
	api_key_role_id BIGINT NOT NULL, 
	permission_id BIGINT NOT NULL, 
	PRIMARY KEY (api_key_role_id, permission_id), 
	FOREIGN KEY(api_key_role_id) REFERENCES api_key_roles (id) ON DELETE CASCADE, 
	FOREIGN KEY(permission_id) REFERENCES permissions (id) ON DELETE CASCADE
)

;

-- جدولة: role_permissions

CREATE TABLE role_permissions (
	role_id BIGINT NOT NULL, 
	permission_id BIGINT NOT NULL, 
	PRIMARY KEY (role_id, permission_id), 
	FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE CASCADE, 
	FOREIGN KEY(permission_id) REFERENCES permissions (id) ON DELETE CASCADE
)

;

-- جدولة: users

CREATE TABLE users (
	id BIGSERIAL NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	username VARCHAR(150) NOT NULL, 
	email VARCHAR(150) NOT NULL, 
	password TEXT NOT NULL, 
	department_id BIGINT, 
	scope_id BIGINT, 
	is_headquarter BOOLEAN DEFAULT 'false' NOT NULL, 
	is_active BOOLEAN DEFAULT 'false' NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(department_id) REFERENCES departments (id) ON DELETE RESTRICT, 
	FOREIGN KEY(scope_id) REFERENCES scopes (id) ON DELETE RESTRICT
)

;

-- جدولة: admin_roles

CREATE TABLE admin_roles (
	admin_id BIGINT NOT NULL, 
	role_id BIGINT NOT NULL, 
	PRIMARY KEY (admin_id, role_id), 
	FOREIGN KEY(admin_id) REFERENCES admins (id) ON DELETE CASCADE, 
	FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE CASCADE
)

;

-- جدولة: ai_training_datasets

CREATE TABLE ai_training_datasets (
	id BIGSERIAL NOT NULL, 
	data_source_type VARCHAR(50) NOT NULL, 
	source TEXT NOT NULL, 
	source_url_or_path TEXT NOT NULL, 
	title TEXT NOT NULL, 
	content TEXT NOT NULL, 
	content_vector VECTOR(1024), 
	doc_type VARCHAR(100) NOT NULL, 
	year INTEGER DEFAULT EXTRACT(YEAR FROM CURRENT_DATE) NOT NULL, 
	chunk_index INTEGER DEFAULT '0' NOT NULL, 
	page INTEGER DEFAULT '0' NOT NULL, 
	parent_document_id BIGINT, 
	user_id BIGINT, 
	admin_id BIGINT, 
	scope_id BIGINT NOT NULL, 
	department_id BIGINT NOT NULL, 
	is_verified_for_training BOOLEAN DEFAULT 'false' NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	department_ids INTEGER[], 
	scope_ids INTEGER[], 
	quality_score SMALLINT DEFAULT '1' NOT NULL, 
	processing_status SMALLINT DEFAULT '0' NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_ai_training_datasets_exactly_one_owner CHECK ((user_id IS NULL) <> (admin_id IS NULL)), 
	FOREIGN KEY(parent_document_id) REFERENCES ai_training_datasets (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT, 
	FOREIGN KEY(admin_id) REFERENCES admins (id) ON DELETE RESTRICT, 
	FOREIGN KEY(scope_id) REFERENCES scopes (id) ON DELETE RESTRICT, 
	FOREIGN KEY(department_id) REFERENCES departments (id) ON DELETE RESTRICT
)

;

-- جدولة: api_keys

CREATE TABLE api_keys (
	id BIGSERIAL NOT NULL, 
	user_id BIGINT NOT NULL, 
	name VARCHAR(100) DEFAULT 'Default Key' NOT NULL, 
	key_hash VARCHAR(255) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE, 
	is_active BOOLEAN DEFAULT 'true' NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;

-- جدولة: sessions

CREATE TABLE sessions (
	id BIGSERIAL NOT NULL, 
	admin_id BIGINT, 
	user_id BIGINT, 
	refresh_token_hash VARCHAR(255) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	revoked_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_sessions_exactly_one_owner CHECK ((admin_id IS NOT NULL AND user_id IS NULL) OR (admin_id IS NULL AND user_id IS NOT NULL)), 
	FOREIGN KEY(admin_id) REFERENCES admins (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;

-- جدولة: user_roles

CREATE TABLE user_roles (
	user_id BIGINT NOT NULL, 
	role_id BIGINT NOT NULL, 
	PRIMARY KEY (user_id, role_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE CASCADE
)

;

-- جدولة: api_key_roles_assoc

CREATE TABLE api_key_roles_assoc (
	api_key_id BIGINT NOT NULL, 
	role_id BIGINT NOT NULL, 
	PRIMARY KEY (api_key_id, role_id), 
	FOREIGN KEY(api_key_id) REFERENCES api_keys (id) ON DELETE CASCADE, 
	FOREIGN KEY(role_id) REFERENCES api_key_roles (id) ON DELETE CASCADE
)

;

-- جدولة: category_datasets_assoc

CREATE TABLE category_datasets_assoc (
	category_id BIGINT NOT NULL, 
	dataset_id BIGINT NOT NULL, 
	PRIMARY KEY (category_id, dataset_id), 
	FOREIGN KEY(category_id) REFERENCES categories (id) ON DELETE CASCADE, 
	FOREIGN KEY(dataset_id) REFERENCES ai_training_datasets (id) ON DELETE CASCADE
)

;

-- جدولة: telegram_bots

CREATE TABLE telegram_bots (
	id BIGSERIAL NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	bot_username VARCHAR(100), 
	bot_token TEXT NOT NULL, 
	bot_type VARCHAR(50) DEFAULT 'system' NOT NULL, 
	user_id BIGINT, 
	admin_id BIGINT, 
	api_key_id BIGINT, 
	department_id BIGINT, 
	webhook_url TEXT, 
	webhook_secret_token VARCHAR(100), 
	is_active BOOLEAN DEFAULT 'true' NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_telegram_bots_owner_matches_type CHECK ((bot_type = 'system' AND user_id IS NULL) OR (bot_type = 'user' AND user_id IS NOT NULL AND admin_id IS NULL)), 
	UNIQUE (bot_token), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(admin_id) REFERENCES admins (id) ON DELETE RESTRICT, 
	FOREIGN KEY(api_key_id) REFERENCES api_keys (id) ON DELETE SET NULL, 
	FOREIGN KEY(department_id) REFERENCES departments (id) ON DELETE SET NULL
)

;

-- جدولة: telegram_chats

CREATE TABLE telegram_chats (
	id BIGSERIAL NOT NULL, 
	bot_id BIGINT NOT NULL, 
	telegram_chat_id BIGINT NOT NULL, 
	username VARCHAR(100), 
	first_name VARCHAR(150), 
	user_id BIGINT, 
	is_active BOOLEAN DEFAULT 'true' NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	is_protected BOOLEAN DEFAULT 'false' NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_bot_chat UNIQUE (bot_id, telegram_chat_id), 
	FOREIGN KEY(bot_id) REFERENCES telegram_bots (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
)

;

-- الفهارس (Indexes) والفهارس الفريدة (Unique Indexes)

-- فهرس: ix_api_key_roles_role_key
CREATE UNIQUE INDEX ix_api_key_roles_role_key ON api_key_roles (role_key);

-- فهرس: idx_audit_logs_action_created
CREATE INDEX idx_audit_logs_action_created ON audit_logs (action, created_at);

-- فهرس: ix_audit_logs_action
CREATE INDEX ix_audit_logs_action ON audit_logs (action);

-- فهرس: ix_audit_logs_actor_id
CREATE INDEX ix_audit_logs_actor_id ON audit_logs (actor_id);

-- فهرس: ix_audit_logs_target_resource
CREATE INDEX ix_audit_logs_target_resource ON audit_logs (target_resource);

-- فهرس: ix_departments_code
CREATE UNIQUE INDEX ix_departments_code ON departments (code);

-- فهرس: ix_permissions_backend_code
CREATE UNIQUE INDEX ix_permissions_backend_code ON permissions (backend_code);

-- فهرس: ix_permissions_display_name
CREATE INDEX ix_permissions_display_name ON permissions (display_name);

-- فهرس: ix_permissions_group_name
CREATE INDEX ix_permissions_group_name ON permissions (group_name);

-- فهرس: ix_roles_role_key
CREATE UNIQUE INDEX ix_roles_role_key ON roles (role_key);

-- فهرس: ix_scopes_code
CREATE UNIQUE INDEX ix_scopes_code ON scopes (code);

-- فهرس: ix_admins_email
CREATE UNIQUE INDEX ix_admins_email ON admins (email);

-- فهرس: ix_admins_username
CREATE UNIQUE INDEX ix_admins_username ON admins (username);

-- فهرس: ix_ai_models_model_identifier
CREATE UNIQUE INDEX ix_ai_models_model_identifier ON ai_models (model_identifier);

-- فهرس: ix_users_email
CREATE UNIQUE INDEX ix_users_email ON users (email);

-- فهرس: ix_users_username
CREATE UNIQUE INDEX ix_users_username ON users (username);

-- فهرس: idx_ai_training_datasets_content_vector
CREATE INDEX idx_ai_training_datasets_content_vector ON ai_training_datasets USING hnsw (content_vector vector_cosine_ops);

-- فهرس: ix_api_keys_key_hash
CREATE UNIQUE INDEX ix_api_keys_key_hash ON api_keys (key_hash);

-- فهرس: ix_api_keys_user_id
CREATE INDEX ix_api_keys_user_id ON api_keys (user_id);

-- فهرس: ix_sessions_admin_id
CREATE INDEX ix_sessions_admin_id ON sessions (admin_id);

-- فهرس: ix_sessions_refresh_token_hash
CREATE UNIQUE INDEX ix_sessions_refresh_token_hash ON sessions (refresh_token_hash);

-- فهرس: ix_sessions_user_id
CREATE INDEX ix_sessions_user_id ON sessions (user_id);

-- فهرس: ix_telegram_bots_admin_id
CREATE INDEX ix_telegram_bots_admin_id ON telegram_bots (admin_id);

-- فهرس: ix_telegram_bots_bot_type
CREATE INDEX ix_telegram_bots_bot_type ON telegram_bots (bot_type);

-- فهرس: ix_telegram_bots_user_id
CREATE INDEX ix_telegram_bots_user_id ON telegram_bots (user_id);

-- فهرس: ix_telegram_chats_bot_id
CREATE INDEX ix_telegram_chats_bot_id ON telegram_chats (bot_id);

-- فهرس: ix_telegram_chats_telegram_chat_id
CREATE INDEX ix_telegram_chats_telegram_chat_id ON telegram_chats (telegram_chat_id);

-- فهرس: ix_telegram_chats_user_id
CREATE INDEX ix_telegram_chats_user_id ON telegram_chats (user_id);
