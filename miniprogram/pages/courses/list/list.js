const app = getApp()

Page({
  data: {
    courses: [],
    loading: true,
    keyword: '',
    page: 1,
    limit: 20,
    hasMore: true
  },

  onLoad() {
    this.loadCourses()
  },

  onPullDownRefresh() {
    this.setData({
      courses: [],
      page: 1,
      hasMore: true
    })
    this.loadCourses().then(() => {
      wx.stopPullDownRefresh()
    })
  },

  onReachBottom() {
    if (this.data.hasMore && !this.data.loading) {
      this.loadCourses()
    }
  },

  async loadCourses() {
    if (this.data.loading || !this.data.hasMore) return

    this.setData({ loading: true })

    try {
      const params = {
        skip: (this.data.page - 1) * this.data.limit,
        limit: this.data.limit
      }

      if (this.data.keyword) {
        params.keyword = this.data.keyword
      }

      const res = await app.request({
        url: '/courses/',
        method: 'GET',
        data: params
      })

      const newCourses = res || []
      const hasMore = newCourses.length >= this.data.limit

      this.setData({
        courses: this.data.page === 1 ? newCourses : [...this.data.courses, ...newCourses],
        page: hasMore ? this.data.page + 1 : this.data.page,
        hasMore: hasMore,
        loading: false
      })
    } catch (error) {
      console.error('加载课程列表失败:', error)
      this.setData({ loading: false })
    }
  },

  onSearchInput(e) {
    this.setData({ keyword: e.detail.value })
  },

  onSearch() {
    this.setData({
      courses: [],
      page: 1,
      hasMore: true
    })
    this.loadCourses()
  },

  goToCourseDetail(e) {
    const courseId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/books/list/list?courseId=${courseId}`
    })
  }
})
