const app = getApp()

Page({
  data: {
    orderId: null,
    order: null,
    loading: true,
    isBuyer: false,
    isSeller: false,
    pickupCode: '',
    dropoffCode: '',
    showPickupModal: false,
    showDropoffModal: false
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
    this.setData({ orderId: parseInt(options.id) })
    this.loadOrderDetail()
  },

  onShow() {
    if (this.data.orderId) {
      this.loadOrderDetail()
    }
  },

  async loadOrderDetail() {
    try {
      this.setData({ loading: true })
      const res = await app.request({
        url: `/orders/${this.data.orderId}`,
        method: 'GET'
      })

      this.setData({
        order: res,
        isBuyer: res.is_buyer,
        isSeller: res.is_seller,
        loading: false
      })
    } catch (error) {
      console.error('加载订单详情失败:', error)
      wx.showToast({
        title: '加载失败',
        icon: 'none'
      })
      this.setData({ loading: false })
    }
  },

  async cancelOrder() {
    const that = this
    wx.showModal({
      title: '确认取消',
      content: '确定要取消这个订单吗？',
      success: async (res) => {
        if (res.confirm) {
          try {
            wx.showLoading({ title: '取消中...' })
            await app.request({
              url: `/orders/${that.data.orderId}/status`,
              method: 'PUT',
              data: { status: '已取消' }
            })
            wx.hideLoading()
            wx.showToast({
              title: '已取消',
              icon: 'success'
            })
            that.loadOrderDetail()
          } catch (error) {
            wx.hideLoading()
            wx.showToast({
              title: '取消失败',
              icon: 'none'
            })
          }
        }
      }
    })
  },

  async assignLocker() {
    const lockers = await this.getAvailableLockers()
    if (lockers.length === 0) {
      wx.showToast({
        title: '暂无可用快递柜',
        icon: 'none'
      })
      return
    }

    const lockerNames = lockers.map(l => `${l.location} (${l.available_boxes}格可用)`)
    
    const that = this
    wx.showActionSheet({
      itemList: lockerNames,
      success: async (res) => {
        const selectedLocker = lockers[res.tapIndex]
        try {
          wx.showLoading({ title: '分配中...' })
          const result = await app.request({
            url: `/orders/${that.data.orderId}/assign-locker`,
            method: 'POST',
            data: { locker_id: selectedLocker.id }
          })
          wx.hideLoading()
          
          that.setData({
            dropoffCode: result.seller_dropoff_code,
            showDropoffModal: true
          })
          
          that.loadOrderDetail()
        } catch (error) {
          wx.hideLoading()
          wx.showToast({
            title: error.message || '分配失败',
            icon: 'none'
          })
        }
      }
    })
  },

  async getAvailableLockers() {
    try {
      const res = await app.request({
        url: '/lockers/',
        method: 'GET',
        data: { available_only: true }
      })
      return res || []
    } catch (error) {
      console.error('获取快递柜失败:', error)
      return []
    }
  },

  showPickupModal() {
    this.setData({ showPickupModal: true })
  },

  hidePickupModal() {
    this.setData({ showPickupModal: false })
  },

  showDropoffModal() {
    this.setData({ showDropoffModal: true })
  },

  hideDropoffModal() {
    this.setData({ showDropoffModal: false })
  },

  inputPickupCode(e) {
    this.setData({ pickupCode: e.detail.value })
  },

  inputDropoffCode(e) {
    this.setData({ dropoffCode: e.detail.value })
  },

  async confirmDropoff() {
    if (!this.data.dropoffCode || this.data.dropoffCode.length < 4) {
      wx.showToast({
        title: '请输入存件码',
        icon: 'none'
      })
      return
    }

    try {
      wx.showLoading({ title: '确认中...' })
      await app.request({
        url: `/orders/${this.data.orderId}/seller-dropoff`,
        method: 'POST',
        data: { verification_code: this.data.dropoffCode }
      })
      wx.hideLoading()
      
      this.setData({ showDropoffModal: false })
      wx.showToast({
        title: '存件成功',
        icon: 'success'
      })
      
      this.loadOrderDetail()
    } catch (error) {
      wx.hideLoading()
      wx.showToast({
        title: error.message || '确认失败',
        icon: 'none'
      })
    }
  },

  async confirmPickup() {
    if (!this.data.pickupCode || this.data.pickupCode.length < 4) {
      wx.showToast({
        title: '请输入取件码',
        icon: 'none'
      })
      return
    }

    try {
      wx.showLoading({ title: '确认中...' })
      await app.request({
        url: `/orders/${this.data.orderId}/buyer-pickup`,
        method: 'POST',
        data: { verification_code: this.data.pickupCode }
      })
      wx.hideLoading()
      
      this.setData({ showPickupModal: false })
      wx.showToast({
        title: '取件成功',
        icon: 'success'
      })
      
      this.loadOrderDetail()
    } catch (error) {
      wx.hideLoading()
      wx.showToast({
        title: error.message || '确认失败',
        icon: 'none'
      })
    }
  },

  callSeller() {
    wx.showToast({
      title: '功能开发中',
      icon: 'none'
    })
  },

  contactSeller() {
    wx.showToast({
      title: '功能开发中',
      icon: 'none'
    })
  }
})
