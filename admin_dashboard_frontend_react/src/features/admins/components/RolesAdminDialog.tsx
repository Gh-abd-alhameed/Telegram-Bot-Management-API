import { Box, Button, Card, CardHeader, Dialog, DialogActions, DialogContent, DialogTitle, Divider, Grid, IconButton, LinearProgress, Typography } from "@mui/material"
import { useAdmin,  useDeleteAdminRole } from "@/features/admins/hooks/useAdmins"
import { useEffect, useState } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import NoData from "@/components/nodata/NoData"

import DeleteIcon from '@mui/icons-material/Delete';
import ConfirmDialog from "@/components/ConfirmDialog"
import { AssignRoleAdminDialog } from "@/features/admins"

interface RolesAdminDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}

export const RolesAdminDialog = ({ open = false, handleClose = () => { }, rowId }: RolesAdminDialogProps) => {
    const { data, isError, isFetching } = useAdmin(rowId)
    const { mutate: mutateDelete, isPending: isPendingDelete } = useDeleteAdminRole()
    const [confirmDelete, setConfirmDelete] = useState(false)
    const [roleId, setRoleId] = useState<number | null>(null)
    const [openAssign, setOpenAssign] = useState<boolean>(false)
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
                            {data?.data?.username || "Roles Admin"}
                        </Typography>
                    </Grid>
                    <Grid size={"auto"}>
                        <Button onClick={() => {
                            setOpenAssign(true)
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
                        (data?.data && Array.isArray(data?.data?.roles)) && data?.data?.roles.map(el => {
                            return (
                                <Grid size={12} key={el.id} >
                                    <Card>
                                        <CardHeader title={
                                            <Typography variant="button">
                                                {el.role_name}
                                            </Typography>
                                        }
                                            subheader={el.role_key}
                                            action={
                                                <IconButton
                                                    onClick={() => {
                                                        setRoleId(el.id)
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
                        (!data?.data || !Array.isArray(data?.data?.roles) || data?.data?.roles.length <= 0) && (
                            <NoData width={"100%"} height='200px' />
                        )
                    }
                </Grid>
            </DialogContent>
            <DialogActions>
                <Button onClick={() => handleClose(false)}>Cancel</Button>
            </DialogActions>
            {
                confirmDelete && (
                    <ConfirmDialog loading={isPendingDelete} funConfirm={() => {
                        if (!rowId) return
                        mutateDelete({
                            role_id: roleId as number,
                            admin_id: rowId
                        }, {
                            onSuccess: () => {
                                setRoleId(null)
                                setConfirmDelete(false)
                            }
                        })
                    }} handleClose={setConfirmDelete} open={confirmDelete} Title='Delete item' Desc='Are you sure you want to delete the item?' btnConfirmColor='error' btnConfirmText='delete' />
                )
            }
            {
                openAssign && (

                    <AssignRoleAdminDialog open={openAssign} handleClose={setOpenAssign} rowId={rowId} />
                )
            }
        </Dialog>
    )
}
