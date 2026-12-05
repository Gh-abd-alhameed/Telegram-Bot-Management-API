import { Box, Button, Card, CardHeader, Dialog, DialogActions, DialogContent, DialogTitle, Divider, Grid, IconButton, LinearProgress, Typography } from "@mui/material"
import { useEffect, useState } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import NoData from "@/components/nodata/NoData"

import DeleteIcon from '@mui/icons-material/Delete';
import ConfirmDialog from "@/components/ConfirmDialog"
import { useAiServer } from "@/features/AiServer/hooks/useAiServer"
import { useDeleteAiModel } from "@/features/AiModels/hooks/useAiModels"
import type { AiModel } from "@/features/AiModels"
import { AddModelDialog } from "@/features/AiServer"
interface Props {
    open: boolean
    handleClose: any
    rowId: number
}


export const AiServerModelsDialog = ({ open = false, handleClose = () => { }, rowId }: Props) => {
    const { data, isError, isFetching } = useAiServer(rowId)
    const { mutate: mutateDelete, isPending: isPendingDelete } = useDeleteAiModel()
    const [confirmDelete, setConfirmDelete] = useState(false)
    const [openAddModel, setOpenAddModel] = useState(false)
    const [modelId, setModelId] = useState<number | null>(null)
    const dispatch = useDispatch()
    useEffect(() => {
        if (isError) {
            dispatch(
                setSnackbar({
                    open: true,
                    msg: "There is an unexpected problem.",
                    status: "error",
                })
            );
            handleClose(false);
        }
    }, [isError, dispatch]);

    return (
        <Dialog
            fullWidth={true}
            open={open}
            onClose={() => {
                handleClose(false)
            }}
        >

            <DialogTitle>
                <Grid container size={12} sx={{
                    alignItems: "center"
                }}>
                    <Grid size={"grow"}>
                        <Typography variant="h6">
                            {data?.data?.name || "Models"}
                        </Typography>
                    </Grid>
                    <Grid size={"auto"}>
                        <Button onClick={() => {
                            setOpenAddModel(true)
                        }} variant="outlined">
                            add
                        </Button>
                    </Grid>
                </Grid>
            </DialogTitle>
            {
                (isFetching) && (
                    <Box sx={{
                        pb: 1
                    }}>
                        <LinearProgress aria-label="Loading…" variant="indeterminate" />
                    </Box>
                )
            }
            <Divider sx={{
            }} variant="fullWidth" />
            <DialogContent>
                <Grid container size={12} spacing={2}>
                    {
                        (data?.data && Array.isArray(data?.data?.models)) && data?.data?.models.map((el: AiModel) => {
                            return (
                                <Grid size={12} key={el.id} >
                                    <Card>
                                        <CardHeader title={
                                            <Typography variant="button">
                                                {el.model_identifier}
                                            </Typography>
                                        }
                                            subheader={el.server_name}
                                            action={
                                                <IconButton
                                                    onClick={() => {
                                                        setModelId(el.id)
                                                        setConfirmDelete(true)
                                                    }}
                                                    aria-label="settings">
                                                    <DeleteIcon color="error" fontSize="small" />
                                                </IconButton>
                                            }
                                            sx={{
                                                // هنا مفتاح التوسيط العمودي للـ action في CardHeader
                                                "& .MuiCardHeader-action": {
                                                    alignSelf: "center",
                                                    m: 0, // تصفير الهامش الافتراضي المائل للأعلى
                                                },
                                            }}
                                        />
                                    </Card>
                                </Grid>
                            )
                        })
                    }
                    {
                        (!data?.data || !Array.isArray(data?.data?.models) || data?.data?.models.length <= 0) && (
                            <NoData width={"100%"} height='200px' />
                        )
                    }
                </Grid>
            </DialogContent>
            <DialogActions>
                <Button onClick={() => handleClose(false)}>Cancel</Button>
            </DialogActions>
            {
                openAddModel && (
                    <AddModelDialog open={openAddModel} handleClose={setOpenAddModel} rowId={rowId as number} />
                )
            }
            {
                confirmDelete && (
                    <ConfirmDialog loading={isPendingDelete} funConfirm={() => {
                        if (!modelId) return
                        mutateDelete(modelId, {
                            onSuccess: () => {
                                setModelId(null)
                                setConfirmDelete(false)
                            }
                        })
                    }} handleClose={setConfirmDelete} open={confirmDelete} Title='Delete item' Desc='Are you sure you want to delete the item?' btnConfirmColor='error' btnConfirmText='delete' />
                )
            }

        </Dialog>
    )
}