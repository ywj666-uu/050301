const app = getApp()

Page({
  data: {
    userInfo: null,
    hasUserInfo: false,
    isLoggedIn: false,
    stats: {
      myBooks: 0,
      soldBooks: 0,
      boughtBooks: 0,
      myOrders: 0
    }
  },

  onLoad() {
    this.checkLoginStatus()
  },

  onShow() {
    this.checkLoginStatus()
    if (this.data.isLoggedIn) {
      this.loadUserStats()
    }
  },

  checkLoginStatus() {
    const token = wx.getStorageSync('token')
    const userInfo = wx.getStorageSync('userInfo')
    
    this.setData({
      isLoggedIn: !!token,
      userInfo: userInfo || null,
      hasUserInfo: !!userInfo
    })
  },

  async loadUserStats() {
    try {
      const booksRes = await app.request({
        url: '/books/my',
        method: 'GET'
      })
      
      const ordersRes = await app.request({
        url: '/orders/',
        method: 'GET'
      })
      
      const myBooks = booksRes.filter(b => b.is_available).length
      const soldBooks = booksRes.filter(b => !b.is_available).length
      const orders = ordersRes || []
      
      this.setData({
        stats: {
          myBooks: myBooks,
          soldBooks: soldBooks,
          boughtBooks: orders.filter(o => o.is_buyer && (o.status === '已完成' || o.status === '已取书')).length,
          myOrders: orders.length
        }
      })
    } catch (error) {
      console.error('加载用户统计失败:', error)
    }
  },

  async handleLogin() {
    wx.showLoading({ title: '登录中...' })
    try {
      await app.login()
      const userInfo = wx.getStorageSync('userInfo')
      this.setData({
        isLoggedIn: true,
        userInfo: userInfo,
        hasUserInfo: true
      })
      this.loadUserStats()
      wx.hideLoading()
      wx.showToast({
        title: '登录成功',
        icon: 'success'
      })
    } catch (error) {
      wx.hideLoading()
      wx.showToast({
        title: '登录失败',
        icon: 'none'
      })
    }
  },

  goToMyBooks() {
    if (!this.data.isLoggedIn) {
      this.showLoginTip()
      return
    }
    wx.navigateTo({
      url: '/pages/books/list/list?filter=my'
    })
  },

  goToMyOrders() {
    if (!this.data.isLoggedIn) {
      this.showLoginTip()
      return
    }
    wx.switchTab({
      url: '/pages/orders/list/list'
    })
  },

  goToMyCourses() {
    if (!this.data.isLoggedIn) {
      this.showLoginTip()
      return
    }
    wx.navigateTo({
      url: '/pages/courses/my-courses/my-courses'
    })
  },

  goToBrowseBooks() {
    wx.switchTab({
      url: '/pages/books/list/list'
    })
  },

  goToUploadBook() {
    if (!this.data.isLoggedIn) {
      this.showLoginTip()
      return
    }
    wx.navigateTo({
      url: '/pages/books/upload/upload'
    })
  },

  showLoginTip() {
    wx.showModal({
      title: '需要登录',
      content: '该功能需要登录后才能使用，是否立即登录？',
      success: (res) => {
        if (res.confirm) {
          this.handleLogin()
        }
      }
    })
  },

  async logout() {
    wx.showModal({
      title: '确认退出',
      content: '确定要退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          wx.removeStorageSync('token')
          wx.removeStorageSync('userInfo')
          app.globalData.token = null
          app.globalData.userInfo = null
          
          this.setData({
            isLoggedIn: false,
            userInfo: null,
            hasUserInfo: false,
            stats: {
              myBooks: 0,
              soldBooks: 0,
              boughtBooks: 0,
              myOrders: 0
            }
          })
          
          wx.showToast({
            title: '已退出登录',
            icon: 'success'
          })
        }
      }
    })
  },

  onShareAppMessage() {
    return {
      title: '校园二手书智能流转平台',
      path: '/pages/index/index'
    }
  }
})
