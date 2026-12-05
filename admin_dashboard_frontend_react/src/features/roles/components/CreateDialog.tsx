import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { useState } from "react"
import { useAddRole } from "@/features/roles/hooks/useRoles"

interface CreateDialogProps {
    open: boolean
    handleClose: any
}

export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddRole()
    const [data, setData] = useState({
        role_name: {
            field: {
                value: "",
                pattern: ""
            },
            error: {
                status: true,
                msg: "required"
            }
        },
        role_key: {
            field: {
                value: "",
                pattern: /^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$/,
            },
            error: {
                status: true,
                msg: "required"
            }
        },
        applies_to: {
            field: {
                value: "admin",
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
        if (data.role_name.error.status || data.role_key.error.status || data.role_name.field.value.length <= 0 || data.role_key.field.value.length <= 0) return
        // إطلاق الطلب وتمرير المدخلات
        mutate({
            role_name: data.role_name.field.value,
            role_key: data.role_key.field.value,
            applies_to: data.applies_to.field.value,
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
            component={"form"}
            onSubmit={handleSubmit}
        >
            <DialogTitle>Create</DialogTitle>
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={data.role_name.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-name">name</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-name"
                                error={data.role_name.error.status}
                                value={data.role_name.field.value}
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
                                                role_name: {
                                                    field: {
                                                        ...pre.role_name.field,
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
                                                role_name: {
                                                    field: {
                                                        ...pre.role_name.field,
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
                                data.role_name.error.status && (
                                    <FormHelperText error id="name-error" sx={{

                                    }}>
                                        {data.role_name.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={data.role_key.error.status} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-code">key</InputLabel>
                            <OutlinedInput
                                autoCapitalize="off"
                                autoComplete="off"
                                id="outlined-adornment-code"
                                error={data.role_key.error.status}
                                value={data.role_key.field.value}
                                disabled={isPending}
                                inputProps={{ dir: "auto" }}
                                fullWidth
                                size="small"
                                label="key"
                                required
                                onChange={(e) => {
                                    e.defaultPrevented
                                    const pattern = new RegExp(data.role_key.field.pattern)
                                    if (pattern.test(e.target.value)) {
                                        setData((pre) => {
                                            return {
                                                ...pre,
                                                role_key: {
                                                    field: {
                                                        ...pre.role_key.field,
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
                                                role_key: {
                                                    field: {
                                                        ...pre.role_key.field,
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
                                data.role_key.error.status && (
                                    <FormHelperText error id="code-error" sx={{

                                    }}>
                                        {data.role_key.error.msg}
                                    </FormHelperText>
                                )
                            }
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-protected">applies to</InputLabel>
                            <Select
                                disabled={isPending}
                                labelId="demo-select-small-protected"
                                id="demo-select-small-protected"
                                value={data.applies_to.field.value}
                                label="applies to"
                                onChange={(e) => {
                                    setData((pre) => {
                                        return {
                                            ...pre,
                                            applies_to: {
                                                field: {
                                                    ...pre.applies_to.field,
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
                            >
                                <MenuItem value={"admin"}>
                                    admin
                                </MenuItem>
                                <MenuItem value={"user"}>
                                    user
                                </MenuItem>
                                <MenuItem value={"both"}>
                                    both
                                </MenuItem>
                            </Select>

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
                    disabled={data.role_name.error.status || data.role_key.error.status || data.role_name.field.value.length <= 0 || data.role_key.field.value.length <= 0 || isPending}
                    loading={isPending}
                    onClick={handleSubmit}
                >create</Button>
            </DialogActions>
        </Dialog>
    )
}