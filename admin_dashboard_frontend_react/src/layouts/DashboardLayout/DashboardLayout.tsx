import { Container,  Box, Paper } from '@mui/material';
import Navbar from '@/layouts/DashboardLayout/Navbar';
import Sidebar from '@/layouts/DashboardLayout/Sidebar';

import { Navigate, Outlet, useLocation } from 'react-router';

import { useSelector } from 'react-redux';
import { access_token, isAuth } from '@/state/states/authSlice';
import { ROUTES } from '@/routes/paths';
import { useCheckAuth } from '@/features/auth/hooks/useLogin';
import { Fragment, Suspense } from 'react';
import LoadingPageDashboard from '@/components/loading/LoadingPageDashboard';
import SidbarMobile from '@/layouts/DashboardLayout/SidbarMobile';


export const DashboardLayout = () => {
    const is_auth = useSelector(isAuth)
    const token = useSelector(access_token)
    const location = useLocation();
    useCheckAuth()
    
    // console.log(JSON.parse(""))
    if (!is_auth) {
        return <Navigate to={ROUTES.LOGIN} replace />
    }
    if (!token) {
        return <Navigate to={ROUTES.LOGIN} replace />;
    }
    return (
        <Box
            sx={{
                height: "100vh",
            }}
        >
            <Box sx={{
                height: "100%",
                display: "grid",
                gridTemplateRows: "auto 1fr",
            }}>
                <Box >
                    <Navbar />
                </Box>
                <Box sx={{
                    height: "100%",
                    display: "grid",
                    gridTemplateRows: "1fr",
                    gridTemplateColumns: "auto 1fr",
                    overflow: "hidden",
                }}>
                    {
                        window.innerWidth > 992 ? (
                            <Paper sx={{ borderRadius: "none", overflow: "hidden", }}>
                                <Sidebar />
                            </Paper>
                        ) : (
                            <Fragment>
                                <SidbarMobile />
                                <Box></Box>
                            </Fragment>
                        )
                    }

                    <Box sx={{ position: "relative" }}>
                        <Box
                            sx={{
                                position: "absolute",
                                top: 0,
                                left: 0,
                                bottom: 0,
                                right: 0,
                                overflow: "auto"
                            }}
                        >
                            <Container maxWidth={'xl'} sx={{
                                py: 2,
                                height: "100%"
                            }}  >
                                <Suspense key={location.pathname} fallback={<LoadingPageDashboard />}>
                                    <Outlet />
                                </Suspense>
                            </Container>

                        </Box>
                    </Box>
                </Box>
            </Box>
        </Box>
    )
}

