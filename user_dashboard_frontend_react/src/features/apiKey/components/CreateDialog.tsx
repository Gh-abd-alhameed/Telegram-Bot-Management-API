import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select, Typography } from "@mui/material"
import { Fragment, useState } from "react"



import { useForm, Controller } from "react-hook-form"

import type { AddApiKey } from "@/features/apiKey"
import { useAddApiKey } from "../hooks/useApiKey"
import ConfirmDialog from "@/components/ConfirmDialog"

interface CreateDialogProps {
    open: boolean
    handleClose: any
}

export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddApiKey()
    const [openShowKey, setOpenShowKey] = useState(false)
    const [key, setKey] = useState("")
    const { reset, handleSubmit, control, formState: { errors } } = useForm<AddApiKey>({
        defaultValues: {
            name: "",
            expiry: "never",
        },
    })


    const onSubmit = (data: AddApiKey) => {
        mutate({
            name: data.name,
            expiry: data.expiry
        }, {
            onSuccess: (data) => {
                reset({
                    name: "",
                    expiry: "never",
                })
                console.log(data)
                setKey(data?.data?.key)
                setOpenShowKey(true)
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
            component="form" onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Create</DialogTitle>
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={!!errors.name} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-name">name</InputLabel>
                            <Controller
                                name="name"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    minLength: {
                                        value: 2,
                                        message: "The minimum number of characters is 2.",
                                    },
                                    maxLength: {
                                        value: 150,
                                        message: "The maximum number of characters is 150",
                                    },
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.name}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="name"
                                        />
                                        {
                                            !!errors.name && (
                                                <FormHelperText>
                                                    {errors.name.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >expiry</InputLabel>
                            <Controller
                                name="expiry"
                                control={control}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="expiry"
                                        >
                                            <MenuItem value={"7d"}>
                                                7d
                                            </MenuItem>
                                            <MenuItem value={"1m"}>
                                                1m
                                            </MenuItem>
                                            <MenuItem value={"6m"}>
                                                6m
                                            </MenuItem>
                                            <MenuItem value={"1y"}>
                                                1y
                                            </MenuItem>
                                            <MenuItem value={"never"}>
                                                never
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
                >create</Button>
            </DialogActions>
            {
                openShowKey && (
                    <ConfirmDialog loading={false} funConfirm={async () => {
                        await navigator.clipboard.writeText(key);
                    }} handleClose={setOpenShowKey} open={openShowKey} Title='Security Notice' Desc={() => {
                        return (
                            <Fragment>
                                <Typography color="warning">
                                    {`Security Notice: Please copy and store this API key safely. For security reasons, you will not be able to view it again.`}
                                </Typography>
                                <Typography >
                                    {`KEY: ${key}`}
                                </Typography>
                            </Fragment>
                        )
                    }} btnConfirmColor='success' btnConfirmText='Copy' />
                )
            }
        </Dialog >
    )
}