import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel,  OutlinedInput } from "@mui/material"
import { Fragment, useEffect, } from "react"
import { Controller, useForm } from "react-hook-form"
import type { EditAiServerApiKey } from "@/features/AiServer"
import { useEditAiServerApiKey } from "@/features/AiServer/hooks/useAiServer"

interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}

export const EditApiKeyServerDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const { mutate, isPending } = useEditAiServerApiKey()
    const { reset, control, handleSubmit, formState: { errors } } = useForm<EditAiServerApiKey>({
        defaultValues: {
            id: 0,
            api_key: "",
        },
    })

    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        if (rowId) {
            reset({
                id: rowId,
            })
        }
    }, [rowId]);
    const onSubmit = (data: EditAiServerApiKey) => {
        // إطلاق الطلب وتمرير المدخلات
        mutate(data, {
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
                        <FormControl error={!!errors.api_key} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >api key</InputLabel>
                            <Controller
                                name="api_key"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}

                                            error={!!errors.api_key}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="api key"
                                        />
                                        {
                                            !!errors.api_key && (
                                                <FormHelperText>
                                                    {errors.api_key.message}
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
                >Save</Button>
            </DialogActions>
        </Dialog>
    )
}