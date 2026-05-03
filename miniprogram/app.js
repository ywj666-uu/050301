App({
  globalData: {
    userInfo: null,
    token: null,
    baseUrl: 'http://localhost:8000/api/v1'
  },

  onLaunch() {
    const token = wx.getStorageSync('token')
    if (token) {
      this.globalData.token = token
      this.checkLoginStatus()
    }
  },

  checkLoginStatus() {
    const token = this.globalData.token
    if (!token) return false
    return true
  },

  async login() {
    try {
      const res = await wx.login()
      if (res.code) {
        const loginRes = await this.request({
          url: '/users/login',
          method: 'POST',
          data: {
            code: res.code
          }
        })
        
        if (loginRes && loginRes.access_token) {
          this.globalData.token = loginRes.access_token
          this.globalData.userInfo = loginRes.user
          wx.setStorageSync('token', loginRes.access_token)
          wx.setStorageSync('userInfo', loginRes.user)
          return loginRes
        }
      }
    } catch (error) {
      console.error('登录失败:', error)
      throw error
    }
  },

  request(options) {
    const token = this.globalData.token
    const header = {
      'Content-Type': 'application/json'
    }
    
    if (token) {
      header['Authorization'] = `Bearer ${token}`
    }
    
    return new Promise((resolve, reject) => {
      wx.request({
        url: this.globalData.baseUrl + options.url,
        method: options.method || 'GET',
        data: options.data || {},
        header: {
          ...header,
          ...options.header
        },
        success: (res) => {
          if (res.statusCode === 200) {
            resolve(res.data)
          } else if (res.statusCode === 401) {
            wx.removeStorageSync('token')
            this.globalData.token = null
            wx.showToast({
              title: '请重新登录',
              icon: 'none'
            })
            setTimeout(() => {
              wx.navigateTo({
                url: '/pages/login/login'
              })
            }, 1500)
            reject(new Error('未授权'))
          } else {
            const errorMsg = res.data?.detail || res.data?.message || '请求失败'
            reject(new Error(errorMsg))
          }
        },
        fail: (error) => {
          console.error('网络请求失败:', error)
          reject(new Error('网络连接失败'))
        }
      })
    })
  },

  uploadFile(options) {
    const token = this.globalData.token
    
    return new Promise((resolve, reject) => {
      wx.uploadFile({
        url: this.globalData.baseUrl + options.url,
        filePath: options.filePath,
        name: options.name || 'file',
        header: {
          'Authorization': `Bearer ${token}`
        },
        formData: options.formData || {},
        success: (res) => {
          if (res.statusCode === 200) {
            try {
              const data = JSON.parse(res.data)
              resolve(data)
            } catch (e) {
              resolve(res.data)
            }
          } else {
            reject(new Error('上传失败'))
          }
        },
        fail: (error) => {
          console.error('文件上传失败:', error)
          reject(new Error('文件上传失败'))
        }
      })
    })
  }
})
