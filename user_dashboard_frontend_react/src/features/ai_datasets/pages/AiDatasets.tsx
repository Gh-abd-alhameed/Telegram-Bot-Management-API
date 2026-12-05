import { Box, Button, ButtonGroup, Grid, LinearProgress, Paper, Table, TableBody, TableCell, TableContainer, TableFooter, TableHead, TablePagination, TableRow, Typography } from '@mui/material';
import Divider from '@mui/material/Divider';
import { useState } from 'react';
import NoData from '@/components/nodata/NoData';
import { CategoriesDatasetsDialog, CreateDialog, EditDialog, type AIDatasets } from '@/features/ai_datasets';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';
import ConfirmDialog from '@/components/ConfirmDialog';

import { useAiDatasets, useDeleteAiDataset } from '@/features/ai_datasets/hooks/useAiDatasets';
import ClassIcon from '@mui/icons-material/Class';



export const AiDatasets = () => {
    const [page, setPage] = useState<number>(1);
    const [limit, setLimit] = useState<number>(10);
    const [openCreate, setOpenCreate] = useState(false)
    const [openEdit, setOpenEdit] = useState(false)
    const { data, isFetching } = useAiDatasets(page, limit)
    const [openAssign, setOpenAssign] = useState(false)
    const { mutate, isPending: isPendingDelete } = useDeleteAiDataset()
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
                            AI Datasets
                        </Typography>
                    </Box>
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
                                    <TableCell align="left">title</TableCell>
                                    <TableCell align="left">content</TableCell>
                                    <TableCell align="left">actions</TableCell>

                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {
                                    data?.data && data?.data?.items?.map((el: AIDatasets, idx: number) => {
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
                                                    {el.title}
                                                </TableCell>
                                                <TableCell align="left">
                                                    <Paper
                                                        sx={{
                                                            p: 2,
                                                            // borderRadius: 2,
                                                            bgcolor: '#1e1e1e', // خلفية داكنة شبيهة بمحررات الكود
                                                            color: '#d4d4d4',
                                                            overflowX: 'auto',   // شريط تمرير أفقي عند الحاجة
                                                            maxHeight: '200px',  // حد أقصى للارتفاع مع تمرير عمودي
                                                        }}
                                                    >
                                                        <Box
                                                            dir="auto"
                                                            sx={{
                                                                m: 0,
                                                                // fontFamily: 'Consolas, "Fira Code", Monaco, "Courier New", Courier, monospace',
                                                                fontSize: '0.875rem',
                                                                lineHeight: 1.5,
                                                                whiteSpace: 'pre-wrap', // يلتف النص إذا كان السطر طويلاً جداً
                                                                wordBreak: 'break-word',
                                                                textAlign: 'start',
                                                            }}
                                                        >
                                                            {el.content}
                                                        </Box>
                                                    </Paper>
                                                </TableCell>
                                                <TableCell align="left">
                                                    <ButtonGroup variant="outlined" aria-label="Basic button group" size='small'>
                                                        <Button
                                                            onClick={() => {
                                                                setRowId(el.id)
                                                                setOpenAssign(true)
                                                            }}
                                                        >
                                                            <ClassIcon fontSize='small' />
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
                                                colSpan={4}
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
                        openAssign && (
                            <CategoriesDatasetsDialog open={openAssign} handleClose={setOpenAssign} rowId={rowId as number} />
                        )
                    }
                </Grid>
            </Grid>
        </Box>
    )
}

