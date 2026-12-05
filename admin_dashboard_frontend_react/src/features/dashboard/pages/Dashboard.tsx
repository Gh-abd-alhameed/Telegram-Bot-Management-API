import { Box, Button, ButtonGroup, Grid,  LinearProgress,  Typography } from '@mui/material';
import Divider from '@mui/material/Divider';


import { Fragment } from 'react/jsx-runtime';
import { useState } from 'react';
import { useDashboard } from '@/features/dashboard/hooks/useDashboard';
import { KpiCard } from '@/features/dashboard';
export const Dashboard = () => {
    const [top, _] = useState(5);
    const [days, setDays] = useState(7);
    const { data, isPending, isFetching, refetch, isStale } = useDashboard(days, top)
    return (
        <Box>
            {
                (isFetching) && (
                    <Box sx={{
                        pb: 1
                    }}>
                        <LinearProgress aria-label="Loading…" variant="indeterminate" />
                    </Box>
                )
            }
            <Grid container size={12}>
                <Box sx={{
                    width: "100%",
                    display: "flex",
                    alignItems: "center"
                }}>
                    <Box sx={{ flexGrow: 1 }}>
                        <Typography variant="h5" component={"div"}>
                            Dashboard
                        </Typography>
                    </Box>
                    {
                        isStale && (
                            <Fragment>
                                <Box>
                                    <Button onClick={() => refetch()} loading={isPending} variant='contained' >
                                        refetch
                                    </Button>
                                </Box>
                                <Box sx={{ px: 1 }}></Box>
                            </Fragment>
                        )
                    }
                    <Box>
                        <ButtonGroup size='small'>
                            <Button onClick={() => days != 7 && setDays(7)} variant={days == 7 ? "contained" : "outlined"}>
                                7 Days
                            </Button>
                            <Button onClick={() => days != 30 && setDays(30)} variant={days == 30 ? "contained" : "outlined"}>
                                30 Days
                            </Button>
                            <Button onClick={() => days != 60 && setDays(60)} variant={days == 60 ? "contained" : "outlined"}>
                                60 Days
                            </Button>
                            <Button onClick={() => days != 90 && setDays(90)} variant={days == 90 ? "contained" : "outlined"}>
                                90 Days
                            </Button>
                        </ButtonGroup>
                    </Box>
                </Box>
                <Grid size={12} sx={{
                    py: 1,
                }}>
                    <Divider orientation="horizontal" sx={{ width: "100%" }} variant="fullWidth" />
                </Grid>
                {
                    (data?.data && data.data.kpis) && (
                        <Grid container size={12} spacing={1}>
                            {
                                data?.data?.kpis?.users && (
                                    <KpiCard title={"Users"} active={data?.data?.kpis?.users.active} inActive={data?.data?.kpis?.users.inactive} total={data?.data?.kpis?.users.total} />
                                )
                            }
                            {
                                data?.data?.kpis?.ai_servers && (
                                    <KpiCard title={"Ai Server"} active={data?.data?.kpis?.ai_servers.active} inActive={data?.data?.kpis?.ai_servers.inactive} total={data?.data?.kpis?.ai_servers.total} />
                                )
                            }
                            {
                                data?.data?.kpis?.ai_models && (
                                    <KpiCard title={"Ai Models"} active={data?.data?.kpis?.ai_models.enabled} inActive={data?.data?.kpis?.ai_models.disabled} total={data?.data?.kpis?.ai_models.total} />
                                )
                            }
                            {
                                data?.data?.kpis?.api_keys && (
                                    <KpiCard title={"API Keys"} active={data?.data?.kpis?.api_keys.active} inActive={data?.data?.kpis?.api_keys.inactive} total={data?.data?.kpis?.api_keys.total} />
                                )
                            }
                            {
                                data?.data?.kpis?.telegram_bots && (
                                    <KpiCard title={"Telegram Bots"} active={data?.data?.kpis?.telegram_bots.active} inActive={data?.data?.kpis?.telegram_bots.inactive} total={data?.data?.kpis?.telegram_bots.total} />
                                )
                            }
                            {
                                data?.data?.kpis?.telegram_chats && (
                                    <KpiCard title={"Telegram Chats"} active={data?.data?.kpis?.telegram_chats.active} inActive={data?.data?.kpis?.telegram_chats.inactive} total={data?.data?.kpis?.telegram_chats.total} />
                                )
                            }
                        </Grid>
                    )
                }
            </Grid>
        </Box>
    )
}