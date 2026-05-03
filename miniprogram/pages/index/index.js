const app = getApp()

Page({
  data: {
    userInfo: null,
    hasUserInfo: false,
    recommendations: [],
    requiredBooks: [],
    newArrivals: [],
    popularBooks: [],
    loading: true,
    banners: [
      { id: 1, image: '/assets/banners/banner1.png', title: '教材循环利用，绿色校园' },
      { id: 2, image: '/assets/banners/banner2.png', title: '智能匹配，快速找到需要的教材' }
    ]
  },

  onLoad() {
    this.checkLogin()
  },

  onShow() {
    if (app.globalData.token) {
      this.loadRecommendations()
      this.loadRequiredBooks()
      this.loadNewArrivals()
      this.loadPopularBooks()
    }
  },

  onPullDownRefresh() {
    this.loadRecommendations()
    this.loadRequiredBooks()
    this.loadNewArrivals()
    this.loadPopularBooks()
    wx.stopPullDownRefresh()
  },

  checkLogin() {
    if (app.globalData.token) {
      const userInfo = wx.getStorageSync('userInfo')
      if (userInfo) {
        this.setData({
          userInfo: userInfo,
          hasUserInfo: true
        })
      }
      this.loadRecommendations()
      this.loadRequiredBooks()
      this.loadNewArrivals()
      this.loadPopularBooks()
    } else {
      this.setData({ loading: false })
    }
  },

  async loadRecommendations() {
    try {
      const res = await app.request({
        url: '/recommendations/for-me',
        method: 'GET',
        data: { limit: 6 }
      })
      this.setData({
        recommendations: res || [],
        loading: false
      })
    } catch (error) {
      console.error('加载推荐失败:', error)
      this.setData({ loading: false })
    }
  },

  async loadRequiredBooks() {
    try {
      const res = await app.request({
        url: '/courses/my/required-books',
        method: 'GET'
      })
      this.setData({
        requiredBooks: res || []
      })
    } catch (error) {
      console.error('加载所需教材失败:', error)
    }
  },

  async loadNewArrivals() {
    try {
      const res = await app.request({
        url: '/recommendations/new-arrivals',
        method: 'GET',
        data: { limit: 4 }
      })
      this.setData({
        newArrivals: res || []
      })
    } catch (error) {
      console.error('加载新书失败:', error)
    }
  },

  async loadPopularBooks() {
    try {
      const res = await app.request({
        url: '/recommendations/popular',
        method: 'GET',
        data: { limit: 4 }
      })
      this.setData({
        popularBooks: res || []
      })
    } catch (error) {
      console.error('加载热门书籍失败:', error)
    }
  },

  goToBookDetail(e) {
    const bookId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/books/detail/detail?id=${bookId}`
    })
  },

  goToBooksList() {
    wx.switchTab({
      url: '/pages/books/list/list'
    })
  },

  goToUpload() {
    if (!app.globalData.token) {
      wx.showToast({
        title: '请先登录',
        icon: 'none'
      })
      return
    }
    wx.navigateTo({
      url: '/pages/books/upload/upload'
    })
  },

  goToMyCourses() {
    if (!app.globalData.token) {
      wx.showToast({
        title: '请先登录',
        icon: 'none'
      })
      return
    }
    wx.navigateTo({
      url: '/pages/courses/my-courses/my-courses'
    })
  },

  searchBook(e) {
    const keyword = e.detail.value
    if (keyword && keyword.trim()) {
      wx.navigateTo({
        url: `/pages/books/list/list?keyword=${encodeURIComponent(keyword)}`
      })
    }
  },

  handleLogin() {
    wx.getUserProfile({
      desc: '用于完善用户资料',
      success: (res) => {
        this.setData({
          userInfo: res.userInfo,
          hasUserInfo: true
        })
        this.doLogin()
      }
    })
  },

  async doLogin() {
    wx.showLoading({ title: '登录中...' })
    try {
      await app.login()
      const userInfo = wx.getStorageSync('userInfo')
      this.setData({
        userInfo: userInfo,
        hasUserInfo: true
      })
      this.loadRecommendations()
      this.loadRequiredBooks()
      this.loadNewArrivals()
      this.loadPopularBooks()
      wx.showToast({ title: '登录成功', icon: 'success' })
    } catch (error) {
      wx.showToast({
        title: '登录失败',
        icon: 'none'
      })
    } finally {
      wx.hideLoading()
    }
  }
})
