import { Box, Button,  Grid,  LinearProgress, Paper, Table, TableBody, TableCell, TableContainer, TableFooter, TableHead, TablePagination, TableRow, Typography } from '@mui/material';
import Divider from '@mui/material/Divider';
import { Fragment } from 'react/jsx-runtime';
import NoData from '@/components/nodata/NoData';
import { useState } from 'react';
import { useAuditLogs } from '@/features/audit_logs/hooks/useAuditLogs';
import type { AuditLogEntry } from '@/features/audit_logs';

export const AudiLogs = () => {
    const [page, setPage] = useState(1);
    const [limit, setLimit] = useState(10);
    const { data, isPending, isFetching, refetch, isStale } = useAuditLogs(page, limit)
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
                            Api Key Roles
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

                    </Box>
                </Box>
                <Grid size={12} sx={{
                    py: 1,
                }}>
                    <Divider orientation="horizontal" sx={{ width: "100%" }} variant="fullWidth" />
                </Grid>
                <Grid size={12}>
                    <TableContainer component={Paper} >
                        <Table sx={{ minWidth: 700, }} aria-label="customized table">
                            <TableHead>
                                <TableRow>
                                    <TableCell align="left">ID</TableCell>
                                    <TableCell align="left">Actor type</TableCell>
                                    <TableCell align="left">Actor ID</TableCell>
                                    <TableCell align="left">Action</TableCell>
                                    <TableCell align="left">Target Resource</TableCell>
                                    <TableCell align="left">Target ID</TableCell>
                                    <TableCell align="left">Changes</TableCell>
                                    <TableCell align="left">Status Code</TableCell>
                                    <TableCell align="left">Created At</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {
                                    data?.data && data?.data?.items.map((el: AuditLogEntry, idx: number) => {
                                        return (
                                            <TableRow
                                                key={idx}
                                                sx={{
                                                    '&:last-child td, &:last-child th': { border: 0 }
                                                }}
                                            >
                                                <TableCell component="th" scope="row">
                                                    {el.id}
                                                </TableCell>
                                                <TableCell component="th" scope="row">
                                                    {el.actor_type}
                                                </TableCell>
                                                <TableCell component="th" scope="row">
                                                    {el.actor_id}
                                                </TableCell>
                                                <TableCell align="left">{el.action}</TableCell>
                                                <TableCell align="left">{el.target_resource}</TableCell>
                                                <TableCell align="left">{el.target_id}</TableCell>
                                                <TableCell align="left">
                                                    <Paper
                                                        elevation={2}
                                                        sx={{
                                                            p: 2,
                                                            borderRadius: 2,
                                                            bgcolor: '#1e1e1e', // خلفية داكنة شبيهة بمحررات الكود
                                                            color: '#d4d4d4',
                                                            overflowX: 'auto',   // شريط تمرير أفقي عند الحاجة
                                                            maxHeight: '400px',  // حد أقصى للارتفاع مع تمرير عمودي
                                                            direction: 'ltr',    // إجباري لعرض الكود من اليسار لليمين حتى لو كانت الواجهة عربية
                                                        }}
                                                    >
                                                        <Box
                                                            component="pre"
                                                            sx={{
                                                                m: 0,
                                                                fontFamily: 'Consolas, "Fira Code", Monaco, "Courier New", Courier, monospace',
                                                                fontSize: '0.875rem',
                                                                lineHeight: 1.5,
                                                                whiteSpace: 'pre-wrap', // يلتف النص إذا كان السطر طويلاً جداً
                                                                wordBreak: 'break-word',
                                                            }}
                                                        >
                                                            <code>{el.changes ? JSON.stringify(el.changes, null, 2) : "-"}</code>
                                                        </Box>
                                                    </Paper>
                                                </TableCell>
                                                <TableCell align="left">{el.status_code}</TableCell>
                                                <TableCell align="left">{el.created_at ? new Date(el.created_at).toLocaleDateString() : "-"}</TableCell>
                                            </TableRow>
                                        )
                                    })
                                }
                            </TableBody>
                            <TableFooter>
                                <TableRow>
                                    {
                                        (data?.data?.items) && (
                                            <TablePagination
                                                rowsPerPageOptions={[10, 25, 50, 100, 1000]}
                                                colSpan={9}
                                                count={data?.data.total_count as number}
                                                rowsPerPage={limit}
                                                page={(data?.data.page as number) - 1}
                                                slotProps={{
                                                    select: {
                                                        inputProps: {
                                                            'aria-label': 'rows per page',
                                                        },
                                                        native: true,
                                                    },
                                                }}
                                                onPageChange={(_: any, newPage: number) => {

                                                    if ((Number(newPage) + 1) == page) return
                                                    setPage(Number(newPage) + 1)
                                                }}
                                                onRowsPerPageChange={(e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
                                                    if (Number(e.target.value) == limit) return
                                                    setLimit(Number(e.target.value))
                                                }}

                                            />
                                        )
                                    }
                                </TableRow>
                            </TableFooter>
                        </Table>
                    </TableContainer>
                    {
                        (!data?.data || data?.data?.items?.length <= 0) && (
                            <NoData width={"100%"} height='200px' />
                        )
                    }
                </Grid>
            </Grid>

        </Box>
    )
}