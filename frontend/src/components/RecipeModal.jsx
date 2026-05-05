import { useEffect, useState } from 'react'

const EMOJIS = ['🍝','🥘','🍲','🥗','🍛','🍜','🥙','🫕','🍱']

export default function RecipeModal({ recipe, index, onClose, fetchNutrition }) {
  const [nutrition, setNutrition] = useState(recipe.nutrition || null)
  const [loading, setLoading] = useState(false)
  const emoji = EMOJIS[index % EMOJIS.length]

  useEffect(() => {
    if (recipe?.id && !nutrition?.caloricBreakdown) {
      setLoading(true)
      fetchNutrition(recipe.id).then(data => {
        if (data) setNutrition(prev => ({ ...prev, ...data }))
        setLoading(false)
      })
    }
  }, [recipe?.id])

  if (!recipe) return null

  const n = nutrition || {}
  const breakdown = n.caloricBreakdown || {}

  return (
    <div className="modal-overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal">
        {/* Header */}
        <div className="modal-header">
          <h2 className="modal-title">{recipe.title}</h2>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>

        {/* Hero Image */}
        {recipe.image
          ? <img className="modal-img" src={recipe.image} alt={recipe.title}
              onError={e => { e.target.style.display='none' }} />
          : <div className="modal-img-placeholder">{emoji}</div>}

        <div className="modal-body">

          {/* Quick stats row */}
          <div className="modal-stats">
            {recipe.readyInMinutes && <div className="stat-chip">⏱ {recipe.readyInMinutes} min</div>}
            {recipe.servings && <div className="stat-chip">🍽 {recipe.servings} servings</div>}
            {recipe.diets?.slice(0,2).map(d => <div key={d} className="stat-chip diet">{d}</div>)}
          </div>

          {/* Summary */}
          {recipe.summary && (
            <>
              <div className="modal-section-title">About</div>
              <p className="modal-summary">{recipe.summary}</p>
            </>
          )}

          {/* Nutrition */}
          <div className="modal-section-title">Nutrition <span className="per-serving">per serving</span></div>
          {loading
            ? <div className="loading-nutrition">Loading nutrition data…</div>
            : (
              <div className="nutrition-grid">
                {[
                  { label: 'Calories', val: n.calories, unit: 'kcal', color: '#C4622D' },
                  { label: 'Protein',  val: n.protein,  unit: 'g',    color: '#7A9E7E' },
                  { label: 'Carbs',    val: n.carbohydrates, unit: 'g', color: '#D4A853' },
                  { label: 'Fat',      val: n.fat,      unit: 'g',    color: '#9B8EC4' },
                  { label: 'Fiber',    val: n.fiber,    unit: 'g',    color: '#5BACAC' },
                ].filter(i => i.val > 0).map(item => (
                  <div className="nut-card" key={item.label}>
                    <div className="nut-card-val" style={{ color: item.color }}>{item.val}{item.unit}</div>
                    <div className="nut-card-label">{item.label}</div>
                  </div>
                ))}
              </div>
            )}

          {/* Caloric breakdown bar */}
          {breakdown.percentProtein > 0 && (
            <div className="caloric-bar-wrap">
              <div className="caloric-bar">
                <div style={{ width: `${breakdown.percentProtein}%`, background: '#7A9E7E' }} title={`Protein ${breakdown.percentProtein}%`} />
                <div style={{ width: `${breakdown.percentFat}%`, background: '#9B8EC4' }} title={`Fat ${breakdown.percentFat}%`} />
                <div style={{ width: `${breakdown.percentCarbs}%`, background: '#D4A853' }} title={`Carbs ${breakdown.percentCarbs}%`} />
              </div>
              <div className="caloric-legend">
                <span><span className="dot" style={{background:'#7A9E7E'}}/> Protein {breakdown.percentProtein}%</span>
                <span><span className="dot" style={{background:'#9B8EC4'}}/> Fat {breakdown.percentFat}%</span>
                <span><span className="dot" style={{background:'#D4A853'}}/> Carbs {breakdown.percentCarbs}%</span>
              </div>
            </div>
          )}

          {/* Ingredients */}
          {recipe.ingredients?.length > 0 && (
            <>
              <div className="modal-section-title" style={{marginTop:'20px'}}>Ingredients</div>
              <div className="ingredient-list">
                {recipe.ingredients.map(ing => (
                  <span key={ing} className="ingredient-pill">{ing}</span>
                ))}
              </div>
            </>
          )}

          {/* Source link */}
          {recipe.sourceUrl && (
            <a href={recipe.sourceUrl} target="_blank" rel="noopener noreferrer" className="source-link">
              View Full Recipe ↗
            </a>
          )}
        </div>
      </div>
    </div>
  )
}
