import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { useState } from "react"
import { useAddDepartment } from "@/features/department/hooks/useDepartments"



interface CreateDialogProps {
    open: boolean
    handleClose: any
}


export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddDepartment()
    const [data, setData] = useState({
        name: {
            field: {
                value: "",
                pattern: ""
            },
            error: {
                status: true,
                msg: "required"
            }
        },
        code: {
            field: {
                value: "",
                pattern: /^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$/,
            },
            error: {
                status: true,
                msg: "required"
            }
        },
        note: {
            field: {
                value: "",
                pattern: "",
            },
            error: {
                status: false,
                msg: ""
            }
        },
        is_protected: {
            field: {
                value: false,
                pattern: "",
            },
            error: {
                status: false,
                msg: ""
            }
        }
    })

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (data.name.error.status || data.code.error.status || data.name.field.value.length <= 0 || data.code.field.value.length <= 0) return
        // إطلاق الطلب وتمرير المدخلات
        mutate({
            name: data.name.field.value,
            code: data.code.field.value,
            note: data.note.field.value,
            is_protected: data.is_protected.field.value,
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
        >
            <DialogTitle>Create</DialogTitle>
            <DialogContent>
                <Grid component={"form"} onSubmit={handleSubmit} container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={data.name.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-name">name</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-name"
                                error={data.name.error.status}
                                value={data.name.field.value}
                                disabled={false}
                                fullWidth
                                inputProps={{ dir: "auto" }}
                                size="small"
                                label="name"
                                required
                                onChange={(e) => {
                                    e.defaultPrevented

                                    if (e.target.value.length > 0) {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                name: {
                                                    field: {
                                                        ...pre.name.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: false,
                                                        msg: ""
                                                    }
                                                }
                                            }
                                        })
                                    } else {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                name: {
                                                    field: {
                                                        ...pre.name.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: true,
                                                        msg: "The value is incorrect."
                                                    }
                                                }
                                            }
                                        })
                                    }
                                }}
                            />
                            {
                                data.name.error.status && (
                                    <FormHelperText error id="name-error" sx={{

                                    }}>
                                        {data.name.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={data.code.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-code">code</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-code"
                                error={data.code.error.status}
                                value={data.code.field.value}
                                disabled={isPending}
                                inputProps={{ dir: "auto" }}
                                fullWidth
                                size="small"
                                label="code"
                                required
                                onChange={(e) => {
                                    e.defaultPrevented
                                    const pattern = new RegExp(data.code.field.pattern)
                                    if (pattern.test(e.target.value)) {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                code: {
                                                    field: {
                                                        ...pre.code.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: false,
                                                        msg: ""
                                                    }
                                                }
                                            }
                                        })
                                    } else {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                code: {
                                                    field: {
                                                        ...pre.code.field,
                                                        value: e.target.value
                                                    },
                                                    error: {
                                                        status: true,
                                                        msg: "The value is incorrect."
                                                    }
                                                }
                                            }
                                        })
                                    }
                                }}
                            />
                            {
                                data.code.error.status && (
                                    <FormHelperText error id="code-error" sx={{

                                    }}>
                                        {data.code.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={data.note.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-note">note</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-note"
                                error={data.note.error.status}
                                value={data.note.field.value}
                                disabled={isPending}
                                inputProps={{ dir: "auto" }}
                                fullWidth
                                size="small"
                                label="note"
                                required
                                onChange={(e) => {
                                    e.defaultPrevented
                                    setData((pre) => {
                                        return {
                                            ...pre,
                                            note: {
                                                field: {
                                                    ...pre.note.field,
                                                    value: e.target.value
                                                },
                                                error: {
                                                    status: false,
                                                    msg: ""
                                                }
                                            }
                                        }
                                    })
                                }}
                            />
                            {
                                data.note.error.status && (
                                    <FormHelperText error id="note-error" sx={{

                                    }}>
                                        {data.note.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-protected">protected</InputLabel>
                            <Select
                                disabled={isPending}
                                labelId="demo-select-small-protected"
                                id="demo-select-small-protected"
                                value={data.is_protected.field.value}
                                label="protected"
                                onChange={(e) => {
                                    setData((pre) => {
                                        return {
                                            ...pre,
                                            is_protected: {
                                                field: {
                                                    ...pre.is_protected.field,
                                                    value: Boolean(e.target.value)
                                                },
                                                error: {
                                                    status: false,
                                                    msg: ""
                                                }
                                            }
                                        }
                                    })
                                }}
                            >
                                <MenuItem value={"true"}>
                                    true
                                </MenuItem>
                                <MenuItem value={"false"}>
                                    false
                                </MenuItem>
                            </Select>

                        </FormControl>
                    </Grid>
                </Grid>
            </DialogContent>
            <DialogActions>
                <Button onClick={() => handleClose(false)}>Cancel</Button>
                <Button
                    type="submit"
                    disabled={data.name.error.status || data.code.error.status || data.name.field.value.length <= 0 || data.code.field.value.length <= 0}
                    loading={isPending}
                    onClick={handleSubmit}
                >create</Button>
            </DialogActions>
        </Dialog>
    )
}