import { useState, useCallback } from 'react'
import UploadZone from './components/UploadZone'
import RecipeCard from './components/RecipeCard'
import RecipeModal from './components/RecipeModal'
import ErrorMessage from './components/ErrorMessage'
import { useRecipes } from './hooks/useRecipes'
import './index.css'

const SUGGESTIONS = ['Butter Chicken','Pad Thai','Tiramisu','Avocado Toast','Ramen','Shakshuka']

const MODE_LABELS = {
  gemini:        { label: 'Gemini Vision', color: '#4285F4', icon: '✨' },
  clip:          { label: 'CLIP Model',    color: '#7A9E7E', icon: '🔬' },
  clip_fallback: { label: 'CLIP (fallback)', color: '#D4A853', icon: '⚡' },
}

export default function App() {
  const { status, identified, recipes, error, identify, search, fetchNutrition, reset } = useRecipes()

  const [image, setImage]         = useState(null)
  const [textQuery, setTextQuery] = useState('')
  const [activeRecipe, setActiveRecipe] = useState(null)
  const [activeIndex, setActiveIndex]   = useState(0)

  const handleImage = useCallback((img) => {
    setImage(img)
    reset()
  }, [reset])

  const handleRemoveImage = () => {
    setImage(null)
    reset()
  }

  const handleIdentify = () => {
    if (image) identify(image.base64, image.mediaType)
  }

  const handleTextSearch = (q) => {
    const query = q || textQuery
    if (!query.trim()) return
    setTextQuery(query)
    search(query)
  }

  const openModal = (recipe, index) => {
    setActiveRecipe(recipe)
    setActiveIndex(index)
  }

  const isLoading = status === 'identifying' || status === 'searching'
  const showSuggestions = status === 'idle' || status === 'error'

  const modeInfo = identified?.mode ? MODE_LABELS[identified.mode] : null

  return (
    <div className="app-shell">
      {/* ── SIDEBAR ─────────────────────────────────────────────── */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          dish<span>lens</span>
          <div className="sidebar-tagline">AI Recipe Finder</div>
        </div>

        {/* Upload / Preview */}
        {!image
          ? <UploadZone onImage={handleImage} />
          : (
            <div className="preview-wrap">
              <img src={image.preview} alt="Uploaded" className="preview-img" />
              <button className="remove-btn" onClick={handleRemoveImage}>✕ Remove</button>
            </div>
          )}

        {/* Divider */}
        <div className="divider"><span>or search by name</span></div>

        {/* Text search — always visible */}
        <div className="search-row">
          <input
            className="text-input"
            type="text"
            placeholder="e.g. Pad Thai, Tiramisu..."
            value={textQuery}
            onChange={e => setTextQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleTextSearch()}
          />
          <button className="search-arrow" onClick={() => handleTextSearch()}>→</button>
        </div>

        {/* Identified dish badge */}
        {identified && identified.dish && (
          <div className="dish-badge">
            <div className="badge-label">
              {identified.confidence ? 'Identified dish' : 'Searching for'}
            </div>
            <div className="badge-dish">{identified.dish}</div>
            {identified.confidence && (
              <div className="badge-meta">
                {identified.confidence} confidence · {identified.cuisine}
              </div>
            )}
            {modeInfo && (
              <div className="badge-mode" style={{ color: modeInfo.color }}>
                {modeInfo.icon} Identified via {modeInfo.label}
                {identified.fallback_reason === 'gemini_low_confidence' &&
                  <span className="badge-fallback-note"> · Gemini was uncertain</span>}
              </div>
            )}
            {identified.description && (
              <div className="badge-desc">{identified.description}</div>
            )}
          </div>
        )}

        {/* Identify button */}
        {image && (
          <button
            className="identify-btn"
            onClick={handleIdentify}
            disabled={isLoading}
          >
            {isLoading ? <span className="btn-spinner" /> : '🔍'}
            {status === 'identifying' ? 'Identifying...' : status === 'searching' ? 'Finding recipes...' : 'Identify & Find Recipes'}
          </button>
        )}

        {/* Suggestions — visible on idle AND after an error */}
        {showSuggestions && (
          <div className="suggestions">
            <div className="suggestions-label">Try a quick search</div>
            <div className="chips">
              {SUGGESTIONS.map(s => (
                <button key={s} className="chip" onClick={() => handleTextSearch(s)}>{s}</button>
              ))}
            </div>
          </div>
        )}

        {/* Error */}
        <ErrorMessage
          error={error}
          onRetry={image ? handleIdentify : undefined}
          onDismiss={reset}
        />
      </aside>

      {/* ── MAIN ────────────────────────────────────────────────── */}
      <main className="main-panel">

        {/* Empty state */}
        {(status === 'idle' || status === 'error') && (
          <div className="empty-state">
            <div className="empty-icon">🍽️</div>
            <h2 className="empty-title">What are we cooking?</h2>
            <p className="empty-sub">
              Upload a photo of any dish and I'll identify it with AI vision,
              then surface the best matching recipes with full nutritional info.
            </p>
          </div>
        )}

        {/* Loading state */}
        {isLoading && (
          <div className="loading-state">
            <div className="big-spinner" />
            <div className="loading-title">
              {status === 'identifying' ? 'Analyzing your image…' : `Finding recipes for ${identified?.dish || 'your dish'}…`}
            </div>
            <div className="loading-sub">
              {status === 'identifying' ? 'Trying Gemini Vision, with CLIP as backup…' : 'Searching across thousands of recipes'}
            </div>
          </div>
        )}

        {/* Results */}
        {status === 'done' && (
          <>
            <div className="results-header">
              <h2 className="results-title">Recipes for "{identified?.dish}"</h2>
              <p className="results-sub">{recipes.length} recipes · with nutritional info</p>
            </div>
            <div className="recipe-grid">
              {recipes.map((r, i) => (
                <RecipeCard key={r.id || i} recipe={r} index={i} onClick={() => openModal(r, i)} />
              ))}
            </div>
          </>
        )}
      </main>

      {/* ── MODAL ───────────────────────────────────────────────── */}
      {activeRecipe && (
        <RecipeModal
          recipe={activeRecipe}
          index={activeIndex}
          onClose={() => setActiveRecipe(null)}
          fetchNutrition={fetchNutrition}
        />
      )}
    </div>
  )
}
