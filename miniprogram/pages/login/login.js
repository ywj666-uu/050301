const app = getApp()

Page({
  data: {
    loading: false,
    userInfo: null,
    hasUserInfo: false
  },

  onLoad() {
    this.checkLoginStatus()
  },

  checkLoginStatus() {
    const token = wx.getStorageSync('token')
    if (token) {
      wx.showToast({
        title: '已登录',
        icon: 'success'
      })
      setTimeout(() => {
        wx.switchTab({
          url: '/pages/index/index'
        })
      }, 1500)
    }
  },

  getUserProfile(e) {
    const that = this
    wx.getUserProfile({
      desc: '用于完善用户资料',
      success: (res) => {
        that.setData({
          userInfo: res.userInfo,
          hasUserInfo: true
        })
        that.doLogin()
      },
      fail: (err) => {
        console.log('获取用户信息失败', err)
        wx.showToast({
          title: '获取用户信息失败',
          icon: 'none'
        })
      }
    })
  },

  async doLogin() {
    this.setData({ loading: true })
    wx.showLoading({ title: '登录中...' })

    try {
      const loginRes = await app.login()
      
      wx.hideLoading()
      this.setData({ loading: false })
      
      wx.showToast({
        title: '登录成功',
        icon: 'success'
      })
      
      setTimeout(() => {
        wx.switchTab({
          url: '/pages/index/index'
        })
      }, 1500)
      
    } catch (error) {
      wx.hideLoading()
      this.setData({ loading: false })
      
      wx.showToast({
        title: error.message || '登录失败',
        icon: 'none'
      })
    }
  },

  goToHome() {
    wx.switchTab({
      url: '/pages/index/index'
    })
  }
})
