import { useRef, useState, useCallback } from 'react'

export default function UploadZone({ onImage }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  const processFile = useCallback((file) => {
    if (!file || !file.type.startsWith('image/')) return
    const reader = new FileReader()
    reader.onload = (e) => {
      const dataUrl = e.target.result
      const base64 = dataUrl.split(',')[1]
      onImage({ base64, mediaType: file.type, preview: dataUrl })
    }
    reader.readAsDataURL(file)
  }, [onImage])

  const onDrop = (e) => {
    e.preventDefault(); setDragging(false)
    processFile(e.dataTransfer.files[0])
  }

  return (
    <div
      className={`upload-zone ${dragging ? 'dragging' : ''}`}
      onClick={() => inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
    >
      <input ref={inputRef} type="file" accept="image/*" style={{ display: 'none' }}
        onChange={e => processFile(e.target.files[0])} />
      <div className="upload-icon">📸</div>
      <p className="upload-title">Drop a food photo</p>
      <p className="upload-sub">Drag & drop or click to upload</p>
      <p className="upload-formats">JPG · PNG · WEBP</p>
    </div>
  )
}
