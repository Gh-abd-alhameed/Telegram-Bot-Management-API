import { Fragment } from "react/jsx-runtime"
import AccountTreeIcon from '@mui/icons-material/AccountTree';
import DomainIcon from '@mui/icons-material/Domain';
import PermContactCalendarIcon from '@mui/icons-material/PermContactCalendar';
import CategoryIcon from '@mui/icons-material/Category';
import StorageIcon from '@mui/icons-material/Storage';
import KeyIcon from '@mui/icons-material/Key';
import TelegramIcon from '@mui/icons-material/Telegram';
import MemoryIcon from '@mui/icons-material/Memory';
import SupervisedUserCircleIcon from '@mui/icons-material/SupervisedUserCircle';
import DashboardIcon from '@mui/icons-material/Dashboard';
import { ROUTES } from "@/routes/paths";
import { matchPath, useLocation, useNavigate } from "react-router";
import { useState } from "react";
import { selectOpenMenu } from "@/state/states/appSlice";
import {  useSelector } from "react-redux";
import { Fade, ListItemButton, ListItemIcon, ListItemText } from "@mui/material";
import { useCheckAccess } from "@/features/auth/hooks/useLogin";
import CheckBoxOutlineBlankIcon from '@mui/icons-material/CheckBoxOutlineBlank';
const ListMenuSideBar = () => {
    const openMenu = useSelector(selectOpenMenu);
    const [hover, _] = useState(false)
    const navigate = useNavigate()
    const { pathname } = useLocation();
    const checkAccess = useCheckAccess()
    return (
        <Fragment>

            <ListItemButton
                selected={!!matchPath({ path: ROUTES.ROOT, end: true }, pathname)}
                onClick={() => {
                    navigate(ROUTES.ROOT)
                }}
                sx={{
                    justifyContent: (openMenu || hover) ? 'initial' : 'center',
                    alignItems: "center"
                }}
            >
                <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                    <CheckBoxOutlineBlankIcon fontSize="medium" />
                </ListItemIcon>
                <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                    <ListItemText
                        sx={{
                            display: (openMenu || hover) ? "block" : "none",
                            minWidth: "150px",
                            "& .MuiListItemText-primary": {
                                fontSize: "0.9rem", // حوالي 12px
                            },
                        }}
                        primary="HOME" />
                </Fade>
            </ListItemButton>
            {
                checkAccess("dashboard_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.INDEX, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.INDEX)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <DashboardIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="dashboard" />
                        </Fade>
                    </ListItemButton>
                )
            }
            {
                checkAccess("admin_account_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.ACCOUNTS, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.ACCOUNTS)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <SupervisedUserCircleIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="accounts" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                checkAccess("scope_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.SCOPES, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.SCOPES)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <AccountTreeIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="scopes" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                checkAccess("department_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.DEPARTMENTS, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.DEPARTMENTS)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <DomainIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="departments" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                checkAccess("user_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.USERS, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.USERS)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <PermContactCalendarIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="users" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                checkAccess("category_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.CATEGORIES, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.CATEGORIES)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <CategoryIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="categories" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                checkAccess("dataset_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.AI_DATASETS, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.AI_DATASETS)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <StorageIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="datasets" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                checkAccess("api_key_view") && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.API_KEYS, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.API_KEYS)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <KeyIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="api keys" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                (checkAccess("telegram_bot_view") || checkAccess("telegram_chat_view")) && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.TELEGRAM_BOTS, end: false }, pathname) || !!matchPath({ path: ROUTES.DASHBOARD.TELEGRAM_CHATS, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.TELEGRAM_BOTS)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <TelegramIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="telegram bots" />
                        </Fade>
                    </ListItemButton>
                )}
            {
                (checkAccess("ai_server_view") || checkAccess("ai_model_view")) && (
                    <ListItemButton
                        selected={!!matchPath({ path: ROUTES.DASHBOARD.AI_SERVERS, end: false }, pathname) || !!matchPath({ path: ROUTES.DASHBOARD.AI_MODELS, end: false }, pathname)}
                        onClick={() => {
                            navigate(ROUTES.DASHBOARD.AI_SERVERS)
                        }}
                        sx={{
                            justifyContent: (openMenu || hover) ? 'initial' : 'center',
                            alignItems: "center"
                        }}
                    >
                        <ListItemIcon sx={(openMenu || hover) ? {} : { minWidth: 0, }}>
                            <MemoryIcon fontSize="medium" />
                        </ListItemIcon>
                        <Fade in={openMenu || hover} timeout={300} unmountOnExit={false}>
                            <ListItemText
                                sx={{
                                    display: (openMenu || hover) ? "block" : "none",
                                    minWidth: "150px",
                                    "& .MuiListItemText-primary": {
                                        fontSize: "0.9rem", // حوالي 12px
                                    },
                                }}
                                primary="ai servers" />
                        </Fade>
                    </ListItemButton>
                )}
        </Fragment>
    )
}

export default ListMenuSideBar