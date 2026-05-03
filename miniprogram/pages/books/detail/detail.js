const app = getApp()

Page({
  data: {
    bookId: null,
    book: null,
    loading: true,
    isOwner: false,
    showContactModal: false,
    showPriceModal: false,
    priceRange: { min: 0, max: 0 },
    suggestedPrice: 0,
    matchedCourses: [],
    potentialBuyers: []
  },

  onLoad(options) {
    if (!options.id) {
      wx.showToast({
        title: '参数错误',
        icon: 'none'
      })
      setTimeout(() => {
        wx.navigateBack()
      }, 1500)
      return
    }
    this.setData({ bookId: parseInt(options.id) })
    this.loadBookDetail()
  },

  async loadBookDetail() {
    try {
      const res = await app.request({
        url: `/books/${this.data.bookId}`,
        method: 'GET'
      })

      const userInfo = wx.getStorageSync('userInfo')
      const isOwner = userInfo && res.owner_id === userInfo.id

      this.setData({
        book: res,
        isOwner: isOwner,
        loading: false
      })

      if (isOwner) {
        this.loadMatchedCourses()
        this.loadPotentialBuyers()
      }
    } catch (error) {
      console.error('加载书籍详情失败:', error)
      wx.showToast({
        title: '加载失败',
        icon: 'none'
      })
      this.setData({ loading: false })
    }
  },

  async loadMatchedCourses() {
    try {
      const res = await app.request({
        url: `/books/${this.data.bookId}/match-courses`,
        method: 'GET'
      })
      this.setData({
        matchedCourses: res || []
      })
    } catch (error) {
      console.error('加载匹配课程失败:', error)
    }
  },

  async loadPotentialBuyers() {
    try {
      const res = await app.request({
        url: `/books/${this.data.bookId}/potential-buyers`,
        method: 'GET'
      })
      this.setData({
        potentialBuyers: res || []
      })
    } catch (error) {
      console.error('加载潜在买家失败:', error)
    }
  },

  previewImage(e) {
    const current = e.currentTarget.dataset.url
    const images = this.data.book.images ? this.data.book.images.split(',') : []
    if (images.length > 0) {
      wx.previewImage({
        current: current,
        urls: images
      })
    }
  },

  async buyBook() {
    const book = this.data.book
    if (!book.is_available) {
      wx.showToast({
        title: '书籍已售出',
        icon: 'none'
      })
      return
    }

    wx.showModal({
      title: '确认购买',
      content: `确定要以 ¥${book.current_price} 购买《${book.title}》吗？`,
      success: async (res) => {
        if (res.confirm) {
          try {
            wx.showLoading({ title: '创建订单中...' })
            const orderRes = await app.request({
              url: '/orders/',
              method: 'POST',
              data: { book_id: this.data.bookId }
            })
            wx.hideLoading()
            
            wx.showToast({
              title: '下单成功',
              icon: 'success'
            })
            
            setTimeout(() => {
              wx.redirectTo({
                url: `/pages/orders/detail/detail?id=${orderRes.id}`
              })
            }, 1500)
          } catch (error) {
            wx.hideLoading()
            wx.showToast({
              title: error.message || '下单失败',
              icon: 'none'
            })
          }
        }
      }
    })
  },

  showContactModal() {
    this.setData({ showContactModal: true })
  },

  hideContactModal() {
    this.setData({ showContactModal: false })
  },

  contactSeller() {
    this.hideContactModal()
    wx.showToast({
      title: '已发送消息',
      icon: 'success'
    })
  },

  async calculatePrice() {
    const book = this.data.book
    if (!book.original_price) {
      wx.showToast({
        title: '请先设置原价',
        icon: 'none'
      })
      return
    }

    try {
      const res = await app.request({
        url: '/books/price/calculate',
        method: 'POST',
        data: {
          original_price: book.original_price,
          condition: book.condition
        }
      })

      this.setData({
        suggestedPrice: res.suggested_price,
        priceRange: res.price_range,
        showPriceModal: true
      })
    } catch (error) {
      wx.showToast({
        title: '计算失败',
        icon: 'none'
      })
    }
  },

  hidePriceModal() {
    this.setData({ showPriceModal: false })
  },

  async useSuggestedPrice() {
    try {
      await app.request({
        url: `/books/${this.data.bookId}`,
        method: 'PUT',
        data: {
          current_price: this.data.suggestedPrice
        }
      })

      this.setData({
        'book.current_price': this.data.suggestedPrice,
        showPriceModal: false
      })

      wx.showToast({
        title: '价格已更新',
        icon: 'success'
      })
    } catch (error) {
      wx.showToast({
        title: '更新失败',
        icon: 'none'
      })
    }
  },

  editBook() {
    wx.navigateTo({
      url: `/pages/books/upload/upload?id=${this.data.bookId}`
    })
  },

  async toggleAvailability() {
    const book = this.data.book
    try {
      await app.request({
        url: `/books/${this.data.bookId}`,
        method: 'PUT',
        data: {
          is_available: !book.is_available
        }
      })

      this.setData({
        'book.is_available': !book.is_available
      })

      wx.showToast({
        title: book.is_available ? '已下架' : '已上架',
        icon: 'success'
      })
    } catch (error) {
      wx.showToast({
        title: '操作失败',
        icon: 'none'
      })
    }
  },

  onShareAppMessage() {
    const book = this.data.book
    return {
      title: `推荐一本好书：《${book?.title || ''}》`,
      path: `/pages/books/detail/detail?id=${this.data.bookId}`
    }
  }
})
