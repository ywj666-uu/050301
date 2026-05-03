const app = getApp()

Page({
  data: {
    activeTab: 'all',
    tabs: [
      { key: 'all', label: '全部' },
      { key: 'pending', label: '待确认' },
      { key: 'in_progress', label: '进行中' },
      { key: 'completed', label: '已完成' }
    ],
    orders: [],
    loading: false,
    hasMore: true,
    page: 1,
    limit: 20
  },

  onLoad() {
    this.loadOrders()
  },

  onShow() {
    this.setData({
      orders: [],
      page: 1,
      hasMore: true
    })
    this.loadOrders()
  },

  onPullDownRefresh() {
    this.setData({
      orders: [],
      page: 1,
      hasMore: true
    })
    this.loadOrders().then(() => {
      wx.stopPullDownRefresh()
    })
  },

  onReachBottom() {
    if (this.data.hasMore && !this.data.loading) {
      this.loadOrders()
    }
  },

  switchTab(e) {
    const tab = e.currentTarget.dataset.tab
    if (tab === this.data.activeTab) return
    
    this.setData({
      activeTab: tab,
      orders: [],
      page: 1,
      hasMore: true
    })
    this.loadOrders()
  },

  async loadOrders() {
    if (this.data.loading || !this.data.hasMore) return

    this.setData({ loading: true })

    try {
      let statusFilter = null
      
      if (this.data.activeTab === 'pending') {
        statusFilter = '待确认'
      } else if (this.data.activeTab === 'in_progress') {
        statusFilter = '待取书'
      } else if (this.data.activeTab === 'completed') {
        statusFilter = '已完成'
      }

      const params = {
        skip: (this.data.page - 1) * this.data.limit,
        limit: this.data.limit
      }

      if (statusFilter) {
        params.status = statusFilter
      }

      const res = await app.request({
        url: '/orders/',
        method: 'GET',
        data: params
      })

      const newOrders = res || []
      const hasMore = newOrders.length >= this.data.limit

      this.setData({
        orders: this.data.page === 1 ? newOrders : [...this.data.orders, ...newOrders],
        page: hasMore ? this.data.page + 1 : this.data.page,
        hasMore: hasMore,
        loading: false
      })
    } catch (error) {
      console.error('加载订单列表失败:', error)
      this.setData({ loading: false })
    }
  },

  goToOrderDetail(e) {
    const orderId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/orders/detail/detail?id=${orderId}`
    })
  },

  getStatusBadge(status) {
    const statusMap = {
      '待确认': { class: 'status-pending', text: '待确认' },
      '待取书': { class: 'status-confirmed', text: '待取书' },
      '已入柜': { class: 'status-in-locker', text: '已入柜' },
      '已取书': { class: 'status-completed', text: '已取书' },
      '已完成': { class: 'status-completed', text: '已完成' },
      '已取消': { class: 'status-cancelled', text: '已取消' }
    }
    return statusMap[status] || { class: '', text: status }
  }
})
