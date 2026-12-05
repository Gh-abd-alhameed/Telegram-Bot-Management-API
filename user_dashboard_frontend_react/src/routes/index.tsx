import { createBrowserRouter } from "react-router";
import { lazy, Suspense } from "react";
import LoadingPage from "@/components/loading/LoadingPage";
import { DashboardLayout } from "@/layouts/DashboardLayout/DashboardLayout";

const LoginPage = lazy(() => import("@/features/auth").then((module) => ({ default: module.LoginPage })))
const AiDatasets = lazy(() => import("@/features/ai_datasets").then((module) => ({ default: module.AiDatasets })))
const ApiKeys = lazy(() => import("@/features/apiKey").then((module) => ({ default: module.ApiKeys })))
const TelegramBots = lazy(() => import("@/features/telegram").then((module) => ({ default: module.TelegramBots })))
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
                path: "/telegram-bots",
                element: (
                    <TelegramBots />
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
    basename: "/user"
});
