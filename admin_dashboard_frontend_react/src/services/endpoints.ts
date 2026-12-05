import { config } from "@/utils/settings";

export const ENDPOINTS = {
    AUTH: {
        LOGIN: config.API_URI + '/auth/login',
        REFRESH: config.API_URI + '/auth/refresh',
        ME: config.API_URI + "/me",
        PERMISSIONS: config.API_URI + "/me/permissions",
        LOGOUT: config.API_URI + "/auth/logout"
    },
    ADMINS: {
        ALL: config.API_URI + '/admins'
    },
    SCOPES: {
        ALL: config.API_URI + "/scopes",
    },
    ADMIN_ROLE: {
        ALL: config.API_URI + "/admin-roles",
        ASSIGN: config.API_URI + "/admin-roles/assign"
    },
    DEPARTMENTS: {
        ALL: config.API_URI + "/departments",
    },
    ROLES: {
        ALL: config.API_URI + "/role",
    },
    PERMISSIONS: {
        ALL: config.API_URI + "/permission",
    },
    ROLE_PERMISSIONS: {
        ALL: config.API_URI + "/role-permissions",
        ASSIGN: config.API_URI + "/role-permissions/assign"
    },
    USER: {
        ALL: config.API_URI + "/users"
    },
    USER_ROLE: {
        ALL: config.API_URI + "/user-roles",
        ASSIGN: config.API_URI + "/user-roles/assign"
    },
    CATEGORIES: {
        ALL: config.API_URI + "/categories"
    },
    AI_DATASETS: {
        ALL: config.API_URI + "/ai-datasets",
    },
    API_KEY: {
        ALL: config.API_URI + "/api-keys",
        ASSIGN: config.API_URI + "/api-keys/assign-role"
    },
    API_KEY_ROLE: {
        ALL: config.API_URI + "/api-key-roles",

    },
    API_KEY_ROLE_PERMISSIONS: {
        ALL: config.API_URI + "/api-key-role-permissions"
    },
    TELEGRAM_BOTS: {
        ALL: config.API_URI + "/telegram-bots"
    },
    TELEGRAM_CHATS: {
        ALL: config.API_URI + "/telegram-chats"
    },
    AUDIT_LOGS: {
        ALL: config.API_URI + "/audit-logs"
    },
    AI_SERVERS: {
        ALL: config.API_URI + "/ai-servers"
    },
    AI_MODELS: {
        ALL: config.API_URI + "/ai-models"
    },
    DASHBOARD: {
        ALL: config.API_URI + "/dashboard"
    }
};