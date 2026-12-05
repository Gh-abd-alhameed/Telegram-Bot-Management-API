import { Box, Button, ButtonGroup, Grid, LinearProgress, Paper, Table, TableBody, TableCell, TableContainer, TableFooter, TableHead, TablePagination, TableRow, Typography } from '@mui/material';
import Divider from '@mui/material/Divider';

import { useState } from 'react';

import NoData from '@/components/nodata/NoData';


import DeleteIcon from '@mui/icons-material/Delete';
import EditIcon from '@mui/icons-material/Edit';
import ThreePIcon from '@mui/icons-material/ThreeP';
import ConfirmDialog from '@/components/ConfirmDialog';
import { type TelegramBot, CreateDialog, EditDialog } from '@/features/telegram';
import { useDeleteTelegramBot, useTelegramBots, useWebhookStatusTelegramBot } from '@/features/telegram/hooks/useTelegram';

import ThreeSixtyIcon from '@mui/icons-material/ThreeSixty';
import { useDispatch } from 'react-redux';
import { setSnackbar } from '@/state/states/appSlice';
import { useNavigate } from 'react-router';
import { ROUTES } from '@/routes/paths';

export const TelegramBots = () => {
    const dispatch = useDispatch()
    const navigate = useNavigate()
    const [page, setPage] = useState<number>(1);
    const [limit, setLimit] = useState<number>(10);
    const [openCreate, setOpenCreate] = useState(false)
    const [openEdit, setOpenEdit] = useState(false)
    const { data, isFetching } = useTelegramBots(page, limit)
    const { mutate, isPending: isPendingDelete } = useDeleteTelegramBot()
    const { mutate: mutateWebHook, isPending: isPendingWebHook } = useWebhookStatusTelegramBot()
    const [confirmDelete, setConfirmDelete] = useState(false)
    const [confirmWebHook, setConfirmWebHook] = useState(false)
    const [confirmValueWebHook, setConfirmValueWebHook] = useState("")
    const [rowId, setRowId] = useState<number | null>(null)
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
                            Telegram Bots
                        </Typography>
                    </Box>
                    <Box>
                        <ButtonGroup size='small'>
                            <Button
                                onClick={() => {
                                    navigate(ROUTES.DASHBOARD.TELEGRAM_CHATS)
                                }}
                                startIcon={
                                    <ThreePIcon fontSize='small' />
                                }
                            >
                                chats
                            </Button>
                            <Button
                                onClick={() => {
                                    setOpenCreate(true)
                                }}
                                variant='contained'>
                                create
                            </Button>
                        </ButtonGroup>
                    </Box>
                </Box>
                <Grid size={12} sx={{
                    py: 1,
                }}>
                    <Divider orientation="horizontal" sx={{ width: "100%" }} variant="fullWidth" />
                </Grid>
                <Grid size={12}>
                    <TableContainer component={Paper}>
                        <Table sx={{ minWidth: 700 }} aria-label="customized table">
                            <TableHead>
                                <TableRow>
                                    <TableCell align="left">ID</TableCell>
                                    <TableCell align="left">Name</TableCell>
                                    <TableCell align="left">User</TableCell>
                                    <TableCell align="left">Bot Username</TableCell>
                                    <TableCell align="left">Bot type</TableCell>
                                    <TableCell align="left">created_at</TableCell>
                                    <TableCell align="left">Active</TableCell>
                                    <TableCell align="left">Protected</TableCell>
                                    <TableCell align="left">actions</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {
                                    data?.data && data?.data?.items?.map((el: TelegramBot, idx: number) => {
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
                                                    {el.name}
                                                </TableCell>
                                                <TableCell component="th" scope="row">
                                                    {el.user ? el.user.username : "-"}
                                                </TableCell>
                                                <TableCell component="th" scope="row">
                                                    {el.bot_username}
                                                </TableCell>
                                                <TableCell align="left">{el.bot_type}</TableCell>
                                                <TableCell align="left">{el.created_at ? new Date(el.created_at).toLocaleDateString() : "-"}</TableCell>
                                                <TableCell align="left">{el.is_active ? "true" : "false"}</TableCell>
                                                <TableCell align="left">{el.is_protected ? "true" : "false"}</TableCell>
                                                <TableCell align="left">
                                                    <ButtonGroup variant="outlined" aria-label="Basic button group" size='small'>
                                                        <Button
                                                            onClick={() => {
                                                                // setRowId()
                                                                mutateWebHook(el.id, {
                                                                    onSuccess: (data) => {
                                                                        dispatch(setSnackbar({
                                                                            status: "success",
                                                                            open: true,
                                                                            msg: data.message
                                                                        }))
                                                                        if (data?.data) {
                                                                            setConfirmValueWebHook(JSON.stringify(data?.data, null, 2))
                                                                            setConfirmWebHook(true)
                                                                        }
                                                                    }
                                                                })
                                                            }}
                                                            loading={isPendingWebHook}
                                                        >
                                                            <ThreeSixtyIcon fontSize='small' />
                                                        </Button>
                                                        <Button
                                                            onClick={() => {
                                                                setRowId(el.id)
                                                                setOpenEdit(true)
                                                            }}
                                                        >
                                                            <EditIcon fontSize='small' />
                                                        </Button>
                                                        <Button
                                                            onClick={() => {
                                                                setRowId(el.id)
                                                                setConfirmDelete(true)
                                                            }}
                                                            color='error'>
                                                            <DeleteIcon fontSize='small' />
                                                        </Button>
                                                    </ButtonGroup>
                                                </TableCell>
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
                        (!data?.data?.items || data?.data?.items?.length <= 0) && (
                            <NoData width={"100%"} height='200px' />
                        )
                    }
                    {
                        openCreate && (
                            <CreateDialog open={openCreate} handleClose={setOpenCreate} />
                        )
                    }
                    {
                        openEdit && (
                            <EditDialog open={openEdit} handleClose={setOpenEdit} rowId={rowId as number} />
                        )
                    }
                    {
                        confirmDelete && (
                            <ConfirmDialog loading={isPendingDelete} funConfirm={() => {
                                if (!rowId) return
                                mutate(rowId as number, {
                                    onSuccess: () => {
                                        setRowId(null)
                                        setConfirmDelete(false)
                                    }
                                })
                            }} handleClose={setConfirmDelete} open={confirmDelete} Title='Delete item' Desc='Are you sure you want to delete the item?' btnConfirmColor='error' btnConfirmText='delete' />
                        )
                    }
                    {
                        confirmWebHook && (
                            <ConfirmDialog
                                Title='WebHook Telegram Bot' Desc={() => {
                                    return (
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
                                                <code>{confirmValueWebHook}</code>
                                            </Box>
                                        </Paper>
                                    )
                                }}
                                loading={false} funConfirm={() => setConfirmWebHook(false)} handleClose={setConfirmWebHook} open={confirmWebHook} btnConfirmColor='warning' btnConfirmText='done' />
                        )
                    }
                </Grid>
            </Grid>
        </Box>
    )
}