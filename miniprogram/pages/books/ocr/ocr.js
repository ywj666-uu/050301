const app = getApp()

Page({
  data: {
    imagePath: '',
    recognizing: false,
    recognized: false,
    result: null,
    confidence: 0,
    showTips: true
  },

  onLoad() {
    this.setData({ showTips: true })
  },

  chooseImage() {
    const that = this
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success(res) {
        const tempFilePath = res.tempFiles[0].tempFilePath
        that.setData({
          imagePath: tempFilePath,
          recognized: false,
          result: null
        })
        that.recognizeImage(tempFilePath)
      }
    })
  },

  takePhoto() {
    const that = this
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['camera'],
      success(res) {
        const tempFilePath = res.tempFiles[0].tempFilePath
        that.setData({
          imagePath: tempFilePath,
          recognized: false,
          result: null
        })
        that.recognizeImage(tempFilePath)
      }
    })
  },

  async recognizeImage(imagePath) {
    try {
      this.setData({ recognizing: true })
      wx.showLoading({ title: '识别中...' })

      const res = await app.uploadFile({
        url: '/ocr/recognize-book',
        filePath: imagePath,
        name: 'image'
      })

      wx.hideLoading()
      
      if (res.success || res.confidence > 0.5) {
        this.setData({
          recognized: true,
          recognizing: false,
          result: res.data,
          confidence: res.confidence
        })
      } else {
        wx.showToast({
          title: '识别失败，请重试',
          icon: 'none'
        })
        this.setData({ recognizing: false })
      }
    } catch (error) {
      wx.hideLoading()
      wx.showToast({
        title: '识别失败',
        icon: 'none'
      })
      this.setData({ recognizing: false })
    }
  },

  useResult() {
    if (!this.data.result) return

    const pages = getCurrentPages()
    const prevPage = pages[pages.length - 2]

    if (prevPage && prevPage.route === 'pages/books/upload/upload') {
      const result = this.data.result
      prevPage.setData({
        'formData.title': result.title || '',
        'formData.isbn': result.isbn || '',
        'formData.edition': result.edition || '',
        'formData.author': result.author || '',
        'formData.publisher': result.publisher || '',
        coverImage: this.data.imagePath,
        'formData.cover_image': this.data.imagePath
      })

      wx.showToast({
        title: '已填充信息',
        icon: 'success'
      })

      setTimeout(() => {
        wx.navigateBack()
      }, 1500)
    } else {
      wx.navigateTo({
        url: '/pages/books/upload/upload'
      })
    }
  },

  reRecognize() {
    this.setData({
      imagePath: '',
      recognized: false,
      result: null,
      confidence: 0
    })
  },

  hideTips() {
    this.setData({ showTips: false })
  }
})
