import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, Grid, InputLabel, MenuItem, Select } from "@mui/material"
import { Fragment, useEffect } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import { Controller, useForm } from "react-hook-form"
import type { EditTelegramChat } from "@/features/telegram_chats"
import { useEditTelegramChat, useTelegramChat } from "@/features/telegram_chats/hooks/useTelegramChats"

interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}

export const EditDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const dispatch = useDispatch()
    const { data, isError } = useTelegramChat(rowId)
    const { mutate, isPending } = useEditTelegramChat()
    const { reset, control, handleSubmit } = useForm<EditTelegramChat>({
        defaultValues: {
            id: 0,
            is_active: true,
            is_protected: false,
        },
    })

    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        const telegram = data?.data;
        if (telegram) {
            reset({
                id: telegram.id,
                is_active: Boolean(telegram.is_active),
                is_protected: Boolean(telegram.is_protected),
            })
        }
    }, [data, reset]);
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
    const onSubmit = (data: EditTelegramChat) => {
        // إطلاق الطلب وتمرير المدخلات
        mutate({
            id: data.id,
            is_active: data.is_active,
            is_protected: data.is_protected
        }, {
            onSuccess: () => {
                handleClose(false)
            }
        })
    };
    return (
        <Dialog
            fullWidth={true}
            open={open}
            onClose={() => {
                handleClose(false)
            }}
            component={"form"} onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Edit</DialogTitle>
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-is_active">active</InputLabel>
                            <Controller
                                name="is_active"
                                control={control}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="active"
                                        >
                                            <MenuItem value={"true"}>
                                                true
                                            </MenuItem>
                                            <MenuItem value={"false"}>
                                                false
                                            </MenuItem>
                                        </Select>
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-protected">protected</InputLabel>
                            <Controller
                                name="is_protected"
                                control={control}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="protected"
                                        >
                                            <MenuItem value={"true"}>
                                                true
                                            </MenuItem>
                                            <MenuItem value={"false"}>
                                                false
                                            </MenuItem>
                                        </Select>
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
                >Save</Button>
            </DialogActions>
        </Dialog>
    )
}