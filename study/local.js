// Files selected by the reader stay in this tab. Only indexed names are used.
const localMedia = new Map()
let openUrl
function clearMedia() {
  if (openUrl) URL.revokeObjectURL(openUrl)
  openUrl = null
}
function stamp(n) {
  // Match the index generator: exact half milliseconds round to even.
  const ticks = n * 1001
  const floor = Math.floor(ticks / 24)
  const ms = ticks % 24 === 12 ? floor + floor % 2 : Math.round(ticks / 24)
  return pad(Math.floor(ms / 60000)) + '-' + pad(Math.floor(ms / 1000) % 60)
    + '.' + String(ms % 1000).padStart(3, '0')
}
function mediaKey(kind, i, a, b) {
  return 'E' + pad(i) + '_' + stamp(a) + '_' +
    (kind === 'f' ? String(a).padStart(5, '0') : stamp(b)) + '_'
}
const stillKeys = new Set(frames.map(([i,a]) => mediaKey('f',i,a)))
const clipKeys = new Set(ranges.map(([i,a,b]) => mediaKey('c',i,a,b)))
$('folder').onchange = event => {
  localMedia.clear()
  let stills = 0, clips = 0
  for (const file of event.target.files) {
    const key = file.name.split('_', 3).join('_') + '_'
    if (localMedia.has(key)) continue
    if (file.name.endsWith('.jpg') && stillKeys.has(key)) stills++
    else if (file.name.endsWith('.mp4') && clipKeys.has(key)) clips++
    else continue
    localMedia.set(key, file)
  }
  event.target.value = ''
  $('status').textContent = '已连接 ' + stills + ' 张静帧 · ' + clips + ' 段剪辑'
  $('detach').hidden = !localMedia.size
  draw()
}
$('detach').onclick = () => {
  clearMedia()
  localMedia.clear()
  $('status').textContent = '已断开，保留内置预览'
  $('detach').hidden = true
  draw()
}
function linkedDetails(kind, index, target) {
  clearMedia()
  if (kind === 's') return
  const [i,a,b] = (kind === 'f' ? frames : ranges)[index]
  const file = localMedia.get(mediaKey(kind,i,a,b))
  const panel = document.createElement('div')
  if (file) {
    openUrl = URL.createObjectURL(file)
    const media = document.createElement(kind === 'f' ? 'img' : 'video')
    media.src = openUrl
    if (kind === 'c') {
      media.controls = true
      media.playsInline = true
      media.preload = 'metadata'
      media.onloadedmetadata = () => {
        if (target != null) media.currentTime = (target-a+0.2) / fps
      }
      for (const delta of [-1,1]) {
        const button = document.createElement('button')
        button.textContent = delta < 0 ? '−1 帧' : '+1 帧'
        button.onclick = () => {
          media.pause()
          const n = Math.floor(media.currentTime*fps+.001)+delta
          media.currentTime = (Math.min(b-a-1,Math.max(0,n))+.2)/fps
        }
        panel.append(button)
      }
      const pos = document.createElement('small')
      media.ontimeupdate = () => pos.textContent = ' F'+Math.min(b-1,a+Math.floor(media.currentTime*fps+.001))
      panel.append(pos)
    } else {
      media.alt = '原尺寸静帧 E'+pad(i)+' F'+a
      $('detail').querySelector('.art').remove()
    }
    panel.prepend(media)
    const code = $('detail').querySelector('code')
    code.previousElementSibling.remove()
    code.remove()
    media.onerror = () => { $('status').textContent = '无法读取，请检查文件或重新连接目录' }
  }
  if (kind === 'f') {
    ranges.forEach(([ep,start,end],j) => {
      if (ep !== i || a < start || a >= end) return
      const link = document.createElement('button')
      link.textContent = (localMedia.has(mediaKey('c',ep,start,end)) ? '▶ 定位到片内' : '查看区间')+
        ' F'+start+'–'+end+' · +'+(a-start)+' 帧'
      link.onclick = () => show('c',j,a)
      panel.append(link)
    })
  }
  $('detail').firstElementChild.after(panel)
}
