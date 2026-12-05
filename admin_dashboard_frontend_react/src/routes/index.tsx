import { createBrowserRouter } from "react-router";
import { lazy, Suspense } from "react";
import LoadingPage from "@/components/loading/LoadingPage";
import { DashboardLayout } from "@/layouts/DashboardLayout/DashboardLayout";

const LoginPage = lazy(() => import("@/features/auth").then((module) => ({ default: module.LoginPage })))
const Admins = lazy(() => import("@/features/admins").then((module) => ({ default: module.Admins })))
const Scopes = lazy(() => import("@/features/scopes").then((module) => ({ default: module.Scopes })))
const Departments = lazy(() => import("@/features/department").then((module) => ({ default: module.Departments })))
const Roles = lazy(() => import("@/features/roles").then((module) => ({ default: module.Roles })))
const PermissionsRoles = lazy(() => import("@/features/roles/pages/PermissionsRoles").then((module: any) => ({ default: module.PermissionsRoles })))
const Users = lazy(() => import("@/features/users").then((module) => ({ default: module.Users })))
const Categories = lazy(() => import("@/features/categories").then((module) => ({ default: module.Categories })))
const AiDatasets = lazy(() => import("@/features/ai_datasets").then((module) => ({ default: module.AiDatasets })))
const ApiKeys = lazy(() => import("@/features/apiKey").then((module) => ({ default: module.ApiKeys })))
const ApiKeyRoles = lazy(() => import("@/features/api_key_role").then((module) => ({ default: module.ApiKeyRoles })))
const PermissionsApiKeyRole = lazy(() => import("@/features/api_key_role").then((module: any) => ({ default: module.PermissionsApiKeyRole })))
const TelegramBots = lazy(() => import("@/features/telegram").then((module) => ({ default: module.TelegramBots })))
const TelegramChats = lazy(() => import("@/features/telegram_chats").then((module) => ({ default: module.TelegramChats })))
const AudiLogs = lazy(() => import("@/features/audit_logs").then((module) => ({ default: module.AudiLogs })))
const AiServers = lazy(() => import("@/features/AiServer").then((module) => ({ default: module.AiServers })))
const AiModels = lazy(() => import("@/features/AiModels").then((module) => ({ default: module.AiModels })))
const Dashboard = lazy(() => import("@/features/dashboard").then((module) => ({ default: module.Dashboard })))
const App = lazy(() => import("@/App"))

export const router = createBrowserRouter([
    {
        path: "/",
        element: <DashboardLayout />,
        children: [
            {
                index: true,
                element: <App />
            },
            {
                path: "/dashboard",
                element: <Dashboard />
            },
            {
                path: "/accounts",
                element: (

                    <Admins />


                )
            },
            {
                path: "/scopes",
                element: (

                    <Scopes />

                )
            },
            {
                path: "/departments",
                element: (

                    <Departments />

                )
            },
            {
                path: "/roles",
                element: (
                    <Roles />
                )
            },
            {
                path: "/role-permissions/:roleId",
                element: (
                    <PermissionsRoles />
                )
            },
            {
                path: "/users",
                element: (
                    <Users />
                )
            },
            {
                path: "/categories",
                element: (
                    <Categories />
                )
            },
            {
                path: "/ai-datasets",
                element: (
                    <AiDatasets />
                )
            },
            {
                path: "/api-keys",
                element: (
                    <ApiKeys />
                )
            },
            {
                path: "/api-key-roles",
                element: (
                    <ApiKeyRoles />
                )
            },
            {
                path: "/api-key-role-permissions/:apikeyRoleId",
                element: (
                    <PermissionsApiKeyRole />
                )
            },
            {
                path: "/telegram-bots",
                element: (
                    <TelegramBots />
                )
            },
            {
                path: "/telegram-chats",
                element: (
                    <TelegramChats />
                )
            },
            {
                path: "/logs",
                element: (
                    <AudiLogs />
                )
            },
            {
                path: "/ai-servers",
                element: (
                    <AiServers />
                )
            },
            {
                path: "/ai-models",
                element: (
                    <AiModels />
                )
            },
        ]
    },
    {
        path: "/login",
        element: (
            <Suspense fallback={<LoadingPage />}>
                <LoginPage />
            </Suspense>
        )
    }
], {
    basename: "/admin"
});
