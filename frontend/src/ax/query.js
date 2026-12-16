import axios from 'axios'

const service = axios.create({
    baseURL: '/api',
    timeout: 5000
})

service.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('apiToken')
        if (token){
            config.headers.Authorization = `Bearer ${token}` 
        }

        return config
    },

    (error) => {
        return Promise.reject(error)
    }
)

service.interceptors.response.use(
    (response) =>{
        return response
    },

    async (error) =>{
        const status = error.response?.status
        if (status === 401){
            localStorage.removeItem('apiToken')
            localStorage.removeItem('userRole')
            localStorage.removeItem('userName')
            // динамический импорт, чтобы не создавать циклическую зависимость с роутером
            const { default: router } = await import('../router')
            if (router.currentRoute.value.name !== 'Login') {
                router.push({ name: 'Login' })
            }
        }
        return Promise.reject(error)
    }
)

export default service