
import {  createTheme } from '@mui/material/styles';


export const googleDashboardDarkPalette = {
    // ألوان الخلفيات والأسطح
    background: {
        default: '#1f1f1f', // الخلفية الأساسية للشاشة (Google Base Surface)
        paper: '#28292a',   // خلفية البطاقات والقوائم الجانبية (Surface Container)
        elevated: '#35363a', // خلفية العناصر العائمة والنوافذ المنبثقة (Popups & Modals)
    },

    // ألوان الهوية والحالات (Google Dark Accents)
    primary: '#8ab4f8',   // أزرق جوجل الشهير في الوضع الليلي (Google Blue)
    secondary: '#c2e7ff', // أزرق مائي خفيف لتحديد العناصر النشطة (Selected state)
    divider: '#3c4043',   // لون الفواصل والحدود القياسي في واجهات جوجل

    // النصوص
    text: {
        primary: '#e8eaed',   // النص الأساسي عالي التباين
        secondary: '#9aa0a6', // النص الفرعي والرموز غير النشطة
        disabled: '#5f6368',  // العناصر المعطلة
    },

    // ألوان التنبيه والعمليات (Status Indicators)
    status: {
        success: '#81c995', // الأخضر المخصص للحالات الإيجابية
        warning: '#fdd663', // الأصفر للتنبيهات
        error: '#f28b82',   // الأحمر للأخطاء والإلغاء
        info: '#8ab4f8',    // الأزرق للمعلومات
    },
};
export const pastelColdPalette = {
    pureWhite: '#FFFFFF',
    iceBlue: '#E7F7FE',
    softBlue: '#BDD4FB',
    softLavender: '#BBA6F7',
};

export const lightThemeApp = createTheme({
    palette: {
        mode: 'light',
        background: {
            default: '#f8f9fa',
            paper: '#ffffff',
        },
        primary: {
            main: '#f9b262',
            light: '#e8f0fe',
            dark: '#b5711e',
            contrastText: '#ffffff',
        },
        secondary: {
            main: '#e8f0fe',
            contrastText: '#f9b262',
        },
        divider: '#dadce0',
        text: {
            primary: '#202124',
            secondary: '#5f6368',
            disabled: '#80868b',
        },
        success: { main: '#1e8e3e' },
        warning: { main: '#f9ab00' },
        error: { main: '#d93025' },
        info: { main: '#1a73e8' },
    },
    shape: {
        borderRadius: 6, // زوايا دقيقة ومستقيمة تناسب أدوات المطورين
    },
    typography: {
        fontFamily: '"Roboto", sans-serif,"Google Sans", "Inter"',
        button: {
            textTransform: 'none',
            fontWeight: 500,
        },
        // خط الأكواد والـ Console
    },
    components: {
        // تبويبات الـ IDE / شريط الأدوات العلوي
        MuiTabs: {
            styleOverrides: {
                root: {
                    minHeight: 40,
                    borderBottom: '1px solid #dadce0',
                    backgroundColor: '#f8f9fa',
                },
                indicator: {
                    backgroundColor: '#b5711e',
                    height: 2,
                },
            },
        },
        MuiTab: {
            styleOverrides: {
                root: {
                    minHeight: 40,
                    padding: '6px 16px',
                    textTransform: 'none',
                    fontSize: '0.85rem',
                    color: '#5f6368',
                    '&.Mui-selected': {
                        color: '#b5711e',
                        fontWeight: 600,
                        backgroundColor: '#ffffff',
                    },
                },
            },
        },
        // إطارات ونوافذ أدوات المطورين المسطحة
        MuiCard: {
            defaultProps: {
                elevation: 0,
                variant: 'outlined',
            },
            styleOverrides: {
                root: {
                    backgroundColor: '#ffffff',
                    borderColor: '#dadce0',
                },
            },
        },
        MuiPaper: {
            defaultProps: {
                elevation: 0,
            },
        },
        // أزرار العمليات المدمجة
        MuiButton: {
            defaultProps: {
                disableElevation: true,
                size: 'small',
            },
            styleOverrides: {
                root: {
                    borderRadius: 4,
                    padding: '4px 12px',
                },
            },
        },
        // شريط الـ Status Bar السفلي
        MuiAppBar: {
            styleOverrides: {
                root: {
                    backgroundColor: '#ffffff',
                    color: '#202124',
                    borderBottom: '1px solid #dadce0',
                    boxShadow: 'none',
                },
            },
        },
    },
})

export const darkThemeApp = createTheme({
    palette: {
        mode: 'dark',
        background: {
            default: '#1f1f1f',
            paper: '#28292a',
        },
        primary: {
            main: '#8ab4f8',
            contrastText: '#1f1f1f',
        },
        secondary: {
            main: '#c2e7ff',
            contrastText: '#041e49',
        },
        divider: '#3c4043',
        text: {
            primary: '#e8eaed',
            secondary: '#9aa0a6',
        },
        success: { main: '#81c995' },
        warning: { main: '#fdd663' },
        error: { main: '#f28b82' },
    },
    shape: {
        borderRadius: 8, // استدارة الحواف المعتمدة في جوجل
    },
    typography: {
        fontFamily: '"Roboto", sans-serif,"Google Sans", "Inter"',
        button: {
            textTransform: 'none', // أزرار جوجل لا تستخدم حروفاً كبيرة إجبارية
            fontWeight: 500,
        },
    },
    components: {
        // إزالة الظلال المفرطة والاعتماد على إطارات خفيفة
        MuiCard: {
            defaultProps: {
                elevation: 0,
                variant: 'outlined',
            },
            styleOverrides: {
                root: {
                    backgroundColor: '#28292a',
                    borderColor: '#3c4043',
                },
            },
        },
        MuiPaper: {
            defaultProps: {
                elevation: 0,
            },
            styleOverrides: {
                root: {
                    backgroundImage: 'none', // إلغاء تدرجات السطوع التلقائية في MUI Dark
                },
            },
        },
        // تنسيق شريط التنقل العلوي (AppBar)
        MuiAppBar: {
            styleOverrides: {
                root: {
                    backgroundColor: '#1f1f1f',
                    borderBottom: '1px solid #3c4043',
                },
            },
        },
        // زر الحركات الأساسية بأسلوب Google Flat/Tonal
        MuiButton: {
            defaultProps: {
                disableElevation: true,
                size: 'small',
            },
            styleOverrides: {
                root: {
                    py: 0.5,
                    borderRadius: 6,
                },
            },
        },
    },
})
