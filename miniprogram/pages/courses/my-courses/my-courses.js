const app = getApp()

Page({
  data: {
    courses: [],
    loading: true,
    showAddModal: false,
    selectedCourses: [],
    allCourses: [],
    searchKeyword: ''
  },

  onLoad() {
    this.loadMyCourses()
    this.loadAllCourses()
  },

  onShow() {
    this.loadMyCourses()
  },

  async loadMyCourses() {
    try {
      this.setData({ loading: true })
      const res = await app.request({
        url: '/courses/my-courses',
        method: 'GET'
      })
      this.setData({
        courses: res || [],
        loading: false
      })
    } catch (error) {
      console.error('加载我的课程失败:', error)
      this.setData({ loading: false })
    }
  },

  async loadAllCourses() {
    try {
      const res = await app.request({
        url: '/courses/',
        method: 'GET'
      })
      this.setData({
        allCourses: res || []
      })
    } catch (error) {
      console.error('加载课程列表失败:', error)
    }
  },

  showAddModal() {
    this.setData({
      showAddModal: true,
      searchKeyword: '',
      selectedCourses: []
    })
  },

  hideAddModal() {
    this.setData({ showAddModal: false })
  },

  onSearchInput(e) {
    this.setData({ searchKeyword: e.detail.value })
  },

  getFilteredCourses() {
    const keyword = this.data.searchKeyword.toLowerCase()
    if (!keyword) return this.data.allCourses
    
    return this.data.allCourses.filter(course => {
      return course.name.toLowerCase().includes(keyword) ||
             course.code.toLowerCase().includes(keyword) ||
             (course.major && course.major.toLowerCase().includes(keyword))
    })
  },

  toggleCourse(e) {
    const courseId = e.currentTarget.dataset.id
    const selectedCourses = [...this.data.selectedCourses]
    const index = selectedCourses.indexOf(courseId)
    
    if (index > -1) {
      selectedCourses.splice(index, 1)
    } else {
      selectedCourses.push(courseId)
    }
    
    this.setData({ selectedCourses })
  },

  async confirmAddCourses() {
    if (this.data.selectedCourses.length === 0) {
      wx.showToast({
        title: '请选择课程',
        icon: 'none'
      })
      return
    }

    try {
      wx.showLoading({ title: '添加中...' })
      
      for (const courseId of this.data.selectedCourses) {
        await app.request({
          url: '/courses/my-courses',
          method: 'POST',
          data: { course_id: courseId }
        })
      }
      
      wx.hideLoading()
      this.hideAddModal()
      this.loadMyCourses()
      
      wx.showToast({
        title: '添加成功',
        icon: 'success'
      })
    } catch (error) {
      wx.hideLoading()
      wx.showToast({
        title: error.message || '添加失败',
        icon: 'none'
      })
    }
  },

  async removeCourse(e) {
    const courseId = e.currentTarget.dataset.id
    const userCourseId = e.currentTarget.dataset.ucId
    
    const that = this
    wx.showModal({
      title: '确认移除',
      content: '确定要从我的课程中移除此课程吗？',
      success: async (res) => {
        if (res.confirm) {
          try {
            await app.request({
              url: `/courses/my-courses/${userCourseId}`,
              method: 'DELETE'
            })
            
            that.loadMyCourses()
            wx.showToast({
              title: '已移除',
              icon: 'success'
            })
          } catch (error) {
            wx.showToast({
              title: '移除失败',
              icon: 'none'
            })
          }
        }
      }
    })
  },

  viewRequiredBooks(e) {
    const courseId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/books/list/list?courseId=${courseId}`
    })
  }
})
