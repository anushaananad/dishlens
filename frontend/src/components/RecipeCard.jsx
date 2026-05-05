const EMOJIS = ['🍝','🥘','🍲','🥗','🍛','🍜','🥙','🫕','🍱']

export default function RecipeCard({ recipe, index, onClick }) {
  const emoji = EMOJIS[index % EMOJIS.length]
  const n = recipe.nutrition || {}

  return (
    <div className="recipe-card" style={{ animationDelay: `${index * 0.06}s` }} onClick={onClick}>
      {recipe.image
        ? <img className="card-img" src={recipe.image} alt={recipe.title}
            onError={e => { e.target.style.display='none'; e.target.nextSibling.style.display='flex' }} />
        : null}
      <div className="card-img-placeholder" style={{ display: recipe.image ? 'none' : 'flex' }}>{emoji}</div>

      <div className="card-body">
        <h3 className="card-title">{recipe.title}</h3>

        <div className="card-meta">
          {recipe.readyInMinutes && <span>⏱ {recipe.readyInMinutes}m</span>}
          {recipe.servings && <span>🍽 {recipe.servings} servings</span>}
          {recipe.diets?.[0] && <span className="diet-tag">{recipe.diets[0]}</span>}
        </div>

        {n.calories > 0 && (
          <div className="card-nutrition">
            <div className="nut-item"><span className="nut-val">{n.calories}</span><span className="nut-label">kcal</span></div>
            <div className="nut-divider" />
            <div className="nut-item"><span className="nut-val">{n.protein}g</span><span className="nut-label">protein</span></div>
            <div className="nut-divider" />
            <div className="nut-item"><span className="nut-val">{n.carbohydrates}g</span><span className="nut-label">carbs</span></div>
            <div className="nut-divider" />
            <div className="nut-item"><span className="nut-val">{n.fat}g</span><span className="nut-label">fat</span></div>
          </div>
        )}
      </div>
    </div>
  )
}
