const app = getApp()

Page({
  data: {
    bookId: null,
    isEdit: false,
    formData: {
      title: '',
      isbn: '',
      edition: '',
      author: '',
      publisher: '',
      original_price: '',
      condition: '良好',
      description: '',
      cover_image: '',
      images: []
    },
    coverImage: '',
    images: [],
    conditions: [
      { label: '全新', value: '全新' },
      { label: '几乎全新', value: '几乎全新' },
      { label: '良好', value: '良好' },
      { label: '一般', value: '一般' },
      { label: '较差', value: '较差' }
    ],
    conditionIndex: 2,
    suggestedPrice: null,
    priceRange: null,
    loading: false,
    submitting: false
  },

  onLoad(options) {
    if (options.id) {
      const bookId = parseInt(options.id)
      this.setData({
        bookId: bookId,
        isEdit: true
      })
      this.loadBookDetail(bookId)
    }
  },

  async loadBookDetail(bookId) {
    try {
      this.setData({ loading: true })
      const res = await app.request({
        url: `/books/${bookId}`,
        method: 'GET'
      })

      const conditionIndex = this.data.conditions.findIndex(
        c => c.value === res.condition
      )

      this.setData({
        formData: {
          title: res.title || '',
          isbn: res.isbn || '',
          edition: res.edition || '',
          author: res.author || '',
          publisher: res.publisher || '',
          original_price: res.original_price ? res.original_price.toString() : '',
          condition: res.condition || '良好',
          description: res.description || '',
          cover_image: res.cover_image || '',
          images: res.images ? res.images.split(',') : []
        },
        coverImage: res.cover_image || '',
        images: res.images ? res.images.split(',') : [],
        conditionIndex: conditionIndex >= 0 ? conditionIndex : 2,
        loading: false
      })

      if (res.original_price) {
        this.calculateSuggestedPrice(
          res.original_price,
          res.condition
        )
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

  goToOCR() {
    wx.navigateTo({
      url: '/pages/books/ocr/ocr'
    })
  },

  inputChange(e) {
    const field = e.currentTarget.dataset.field
    const value = e.detail.value
    this.setData({
      [`formData.${field}`]: value
    })

    if (field === 'original_price' || field === 'condition') {
      const originalPrice = parseFloat(this.data.formData.original_price)
      if (originalPrice > 0) {
        this.calculateSuggestedPrice(
          originalPrice,
          this.data.formData.condition
        )
      }
    }
  },

  bindConditionChange(e) {
    const index = e.detail.value
    const condition = this.data.conditions[index].value
    this.setData({
      conditionIndex: index,
      'formData.condition': condition
    })

    const originalPrice = parseFloat(this.data.formData.original_price)
    if (originalPrice > 0) {
      this.calculateSuggestedPrice(originalPrice, condition)
    }
  },

  async calculateSuggestedPrice(originalPrice, condition) {
    try {
      const res = await app.request({
        url: '/books/price/calculate',
        method: 'POST',
        data: {
          original_price: originalPrice,
          condition: condition
        }
      })

      this.setData({
        suggestedPrice: res.suggested_price,
        priceRange: res.price_range
      })
    } catch (error) {
      console.error('计算建议价格失败:', error)
    }
  },

  chooseCoverImage() {
    const that = this
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success(res) {
        const tempFilePath = res.tempFiles[0].tempFilePath
        that.setData({
          coverImage: tempFilePath,
          'formData.cover_image': tempFilePath
        })
      }
    })
  },

  chooseImages() {
    const that = this
    const remaining = 9 - this.data.images.length
    
    if (remaining <= 0) {
      wx.showToast({
        title: '最多上传9张图片',
        icon: 'none'
      })
      return
    }

    wx.chooseMedia({
      count: remaining,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success(res) {
        const newImages = res.tempFiles.map(f => f.tempFilePath)
        const images = [...that.data.images, ...newImages]
        that.setData({
          images: images,
          'formData.images': images
        })
      }
    })
  },

  deleteImage(e) {
    const index = e.currentTarget.dataset.index
    const images = [...this.data.images]
    images.splice(index, 1)
    this.setData({
      images: images,
      'formData.images': images
    })
  },

  previewImage(e) {
    const current = e.currentTarget.dataset.url
    wx.previewImage({
      current: current,
      urls: this.data.images
    })
  },

  async submitForm() {
    const formData = this.data.formData

    if (!formData.title.trim()) {
      wx.showToast({
        title: '请输入书名',
        icon: 'none'
      })
      return
    }

    if (!formData.original_price || parseFloat(formData.original_price) <= 0) {
      wx.showToast({
        title: '请输入原价',
        icon: 'none'
      })
      return
    }

    this.setData({ submitting: true })
    wx.showLoading({ title: this.data.isEdit ? '更新中...' : '发布中...' })

    try {
      const submitData = {
        title: formData.title,
        isbn: formData.isbn || null,
        edition: formData.edition || null,
        author: formData.author || null,
        publisher: formData.publisher || null,
        original_price: parseFloat(formData.original_price),
        condition: formData.condition,
        description: formData.description || null,
        cover_image: formData.cover_image || null,
        images: formData.images.length > 0 ? formData.images : null
      }

      if (this.data.isEdit) {
        await app.request({
          url: `/books/${this.data.bookId}`,
          method: 'PUT',
          data: submitData
        })
      } else {
        await app.request({
          url: '/books/',
          method: 'POST',
          data: {
            book_data: JSON.stringify(submitData)
          }
        })
      }

      wx.hideLoading()
      wx.showToast({
        title: this.data.isEdit ? '更新成功' : '发布成功',
        icon: 'success'
      })

      setTimeout(() => {
        wx.navigateBack()
      }, 1500)
    } catch (error) {
      wx.hideLoading()
      wx.showToast({
        title: error.message || '操作失败',
        icon: 'none'
      })
    } finally {
      this.setData({ submitting: false })
    }
  }
})
