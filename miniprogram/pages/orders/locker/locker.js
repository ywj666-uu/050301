const app = getApp()

Page({
  data: {
    lockers: [],
    loading: true,
    building: '',
    buildings: []
  },

  onLoad() {
    this.loadLockers()
    this.loadBuildings()
  },

  onShow() {
    this.loadLockers()
  },

  async loadLockers() {
    try {
      this.setData({ loading: true })
      
      const params = {
        available_only: true
      }
      
      if (this.data.building) {
        params.building = this.data.building
      }

      const res = await app.request({
        url: '/lockers/',
        method: 'GET',
        data: params
      })

      this.setData({
        lockers: res || [],
        loading: false
      })
    } catch (error) {
      console.error('加载快递柜失败:', error)
      this.setData({ loading: false })
    }
  },

  async loadBuildings() {
    try {
      const res = await app.request({
        url: '/lockers/buildings/list',
        method: 'GET'
      })
      
      this.setData({
        buildings: res.buildings || []
      })
    } catch (error) {
      console.error('加载楼栋列表失败:', error)
    }
  },

  onBuildingChange(e) {
    const building = e.detail.value
    this.setData({ 
      building: building,
      lockers: []
    })
    this.loadLockers()
  },

  goToLockerDetail(e) {
    const lockerId = e.currentTarget.dataset.id
    wx.navigateTo({
      url: `/pages/orders/detail/detail?lockerId=${lockerId}`
    })
  },

  refresh() {
    this.loadLockers()
  }
})
