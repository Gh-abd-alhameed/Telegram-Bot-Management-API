import { Box, Button, ButtonGroup, Grid,  LinearProgress, Paper, Table, TableBody, TableCell, TableContainer, TableFooter, TableHead, TablePagination, TableRow, Typography } from '@mui/material';
import Divider from '@mui/material/Divider';


import { Fragment } from 'react/jsx-runtime';
import NoData from '@/components/nodata/NoData';
import { useState } from 'react';
import ConfirmDialog from '@/components/ConfirmDialog';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';

import { CreateDialog, EditDialog } from '@/features/api_key_role';
import VpnKeyIcon from '@mui/icons-material/VpnKey';
import { useNavigate } from 'react-router';
import { ROUTES } from '@/routes/paths';
import { useApiKeyRoles, useDeleteApiKeyRole } from '@/features/api_key_role/hooks/useApiKeyRole';
import type { ApiKeyRole } from '@/features/api_key_role';

export const ApiKeyRoles = () => {
    const navigate = useNavigate()
    const [openCreate, setOpenCreate] = useState(false)
    const [openEdit, setOpenEdit] = useState(false)
    const [confirmDelete, setConfirmDelete] = useState(false)
    const [rowId, setRowId] = useState<number | null>(null)
    const [page, setPage] = useState(1);
    const [limit, setLimit] = useState(10);
    const { data, isPending, isFetching, refetch, isStale } = useApiKeyRoles(page, limit)
    const { mutate, isPending: isPendingDelete } = useDeleteApiKeyRole()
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
                        <Button
                            onClick={() => {
                                setOpenCreate(true)
                            }}
                            variant='contained' >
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
                                    <TableCell align="left">Key</TableCell>
                                    <TableCell align="left">Protected</TableCell>
                                    <TableCell align="left">actions</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {
                                    data?.data && data?.data?.items.map((el: ApiKeyRole, idx: number) => {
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
                                                    {el.role_name}
                                                </TableCell>
                                                <TableCell component="th" scope="row">
                                                    {el.role_key}
                                                </TableCell>
                                                <TableCell align="left">{el.is_protected ? "true" : "false"}</TableCell>
                                                <TableCell align="left">
                                                    <ButtonGroup variant="outlined" aria-label="Basic button group" size='small'>
                                                        <Button
                                                            onClick={() => {
                                                                setRowId(el.id)
                                                                navigate(ROUTES.DASHBOARD.API_KEY_ROLE_PERMISSIONS + `/${el.id}`)
                                                            }}
                                                        >
                                                            <VpnKeyIcon fontSize='small' />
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
                                                colSpan={5}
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

        </Box>
    )
}