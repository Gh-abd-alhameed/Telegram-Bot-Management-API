import { Box, Button, ButtonGroup, Grid, LinearProgress, Paper, Table, TableBody, TableCell, TableContainer, TableFooter, TableHead, TablePagination, TableRow, Typography } from '@mui/material';
import Divider from '@mui/material/Divider';

import { useState } from 'react';

import NoData from '@/components/nodata/NoData';


import DeleteIcon from '@mui/icons-material/Delete';
import ConfirmDialog from '@/components/ConfirmDialog';
import { CreateDialog, RolesApiKeyDialog, type ApiKey } from '@/features/apiKey';
import { useApiKeys, useDeleteApiKey } from '@/features/apiKey/hooks/useApiKey';
import HttpsIcon from '@mui/icons-material/Https';
export const ApiKeys = () => {
    const [page, setPage] = useState<number>(1);
    const [limit, setLimit] = useState<number>(10);
    const [openCreate, setOpenCreate] = useState(false)
    const [openRolesApiKey, setOpenRolesApiKey] = useState(false)

    const { data, isFetching } = useApiKeys(page, limit)
    const { mutate, isPending: isPendingDelete } = useDeleteApiKey()
    const [confirmDelete, setConfirmDelete] = useState(false)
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
                            API KEYS
                        </Typography>
                    </Box>
                    <Box>
                        <Button
                            onClick={() => {
                                setOpenCreate(true)
                            }}
                            variant='contained'>
                            create
                        </Button>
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
                                    <TableCell align="left">expires_at</TableCell>
                                    <TableCell align="left">created_at</TableCell>
                                    <TableCell align="left">Protected</TableCell>
                                    <TableCell align="left">actions</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {
                                    data?.data && data?.data?.items?.map((el: ApiKey, idx: number) => {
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
                                                    {el.user?.username}
                                                </TableCell>
                                                <TableCell align="left">{el.expires_at ? new Date(el.expires_at).toLocaleDateString() : "-"}</TableCell>
                                                <TableCell align="left">{el.created_at ? new Date(el.created_at).toLocaleDateString() : "-"}</TableCell>
                                                <TableCell align="left">{el.is_protected ? "true" : "false"}</TableCell>
                                                <TableCell align="left">
                                                    <ButtonGroup variant="outlined" aria-label="Basic button group" size='small'>
                                                        <Button
                                                            onClick={() => {
                                                                setRowId(el.id)
                                                                setOpenRolesApiKey(true)
                                                            }}
                                                        >
                                                            <HttpsIcon fontSize='small' />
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
                                                colSpan={7}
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
                        openRolesApiKey && (
                            <RolesApiKeyDialog open={openRolesApiKey} handleClose={setOpenRolesApiKey} rowId={rowId as number} />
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
                </Grid>
            </Grid>
        </Box>
    )
}