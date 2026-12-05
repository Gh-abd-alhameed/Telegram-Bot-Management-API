
import { useRoles } from "@/features/roles/hooks/useRoles"
import { Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, LinearProgress, MenuItem, Select } from "@mui/material"
import { Controller, useForm } from "react-hook-form"
import { Fragment } from "react/jsx-runtime"
import { useAssignAdminRole } from "@/features/admins/hooks/useAdmins"

interface AssignRoleAdminDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}
interface InputForm {
    role_id: number | null
}
export const AssignRoleAdminDialog = ({ open = false, handleClose = () => { }, rowId }: AssignRoleAdminDialogProps) => {
    const { data, isFetching } = useRoles(1, 1000, "admin")
    const { mutate, isPending } = useAssignAdminRole()
    const { reset, handleSubmit, formState: { errors }, control } = useForm<InputForm>({
        defaultValues: {
            role_id: null
        }
    })
    const onSubmit = (data: InputForm) => {
        mutate({
            admin_id: rowId,
            role_id: Number(data.role_id)
        }, {
            onSuccess: () => {
                reset({
                    role_id: null
                })
            }
        })
    }
    return (
        <Dialog
            fullWidth={true}
            open={open}
            onClose={() => {
                handleClose(false)
            }}
            component="form" onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Create</DialogTitle>
            {
                (isPending) && (
                    <Box sx={{
                        pb: 1
                    }}>
                        <LinearProgress aria-label="Loading…" variant="indeterminate" />
                    </Box>
                )
            }
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>

                    <Grid size={12}>
                        <FormControl error={!!errors.role_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-role_id">role</InputLabel>
                            <Controller
                                name="role_id"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.role_id}
                                            label="role"
                                            value={field.value || ""}
                                        >
                                            {
                                                isFetching && (
                                                    <MenuItem>
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                (data?.data && data.data.total_count > 0) && data?.data?.items.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id as number}>
                                                            {el.role_name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.role_id && (
                                                <FormHelperText >
                                                    {errors.role_id.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                </Grid>
            </DialogContent>
            <DialogActions>
                <Button onClick={() => handleClose(false)}>Cancel</Button>
                <Button
                    type="submit"
                    disabled={isPending}
                    loading={isPending}
                >create</Button>
            </DialogActions>
        </Dialog >
    )
}
