const app = getApp()

Page({
  data: {
    books: [],
    keyword: '',
    page: 1,
    limit: 20,
    loading: false,
    hasMore: true,
    isSearch: false
  },

  onLoad(options) {
    if (options.keyword) {
      this.setData({
        keyword: decodeURIComponent(options.keyword),
        isSearch: true
      })
    }
    this.loadBooks()
  },

  onPullDownRefresh() {
    this.setData({
      page: 1,
      books: [],
      hasMore: true
    })
    this.loadBooks().then(() => {
      wx.stopPullDownRefresh()
    })
  },

  onReachBottom() {
    if (this.data.hasMore && !this.data.loading) {
      this.loadBooks()
    }
  },

  async loadBooks() {
    if (this.data.loading || !this.data.hasMore) return

    this.setData({ loading: true })
    wx.showLoading({ title: '加载中...' })

    try {
      const params = {
        skip: (this.data.page - 1) * this.data.limit,
        limit: this.data.limit,
        is_available: true
      }

      if (this.data.keyword) {
        params.keyword = this.data.keyword
      }

      const res = await app.request({
        url: '/books/',
        method: 'GET',
        data: params
      })

      const newBooks = res || []
      const hasMore = newBooks.length >= this.data.limit

      this.setData({
        books: this.data.page === 1 ? newBooks : [...this.data.books, ...newBooks],
        page: hasMore ? this.data.page + 1 : this.data.page,
        hasMore: hasMore,
        loading: false
      })

      wx.hideLoading()
    } catch (error) {
      console.error('加载书籍列表失败:', error)
      wx.hideLoading()
      wx.showToast({
        title: '加载失败',
        icon: 'none'
      })
      this.setData({ loading: false })
    }
  },

  onSearchInput(e) {
    this.setData({
      keyword: e.detail.value
    })
  },

  onSearch() {
    this.setData({
      page: 1,
      books: [],
      hasMore: true,
      isSearch: this.data.keyword.length > 0
    })
    this.loadBooks()
  },

  goToBookDetail(e) {
    const bookId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/books/detail/detail?id=${bookId}`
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
  }
})
