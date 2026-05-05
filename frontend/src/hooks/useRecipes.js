import { useState, useCallback } from 'react'
import { identifyDish, searchRecipes, getNutrition } from '../utils/api'

export function useRecipes() {
  const [state, setState] = useState({
    status: 'idle',       // idle | identifying | searching | done | error
    identified: null,
    recipes: [],
    error: null,
  })

  const identify = useCallback(async (imageBase64, mediaType) => {
    setState(s => ({ ...s, status: 'identifying', error: null, identified: null, recipes: [] }))
    try {
      const result = await identifyDish(imageBase64, mediaType)
      setState(s => ({ ...s, identified: result, status: 'searching', error: null }))
      const { results } = await searchRecipes(result.dish)
      setState(s => ({ ...s, recipes: results, status: 'done', error: null }))
    } catch (err) {
      setState(s => ({ ...s, status: 'error', error: err.message ?? 'Something went wrong' }))
    }
  }, [])

  const search = useCallback(async (dish) => {
    // Always clear the error so a text search works even after a failed image scan
    setState(s => ({ ...s, status: 'searching', error: null, identified: null, recipes: [] }))
    try {
      const { results } = await searchRecipes(dish)
      setState(s => ({
        ...s,
        recipes: results,
        status: 'done',
        error: null,
        identified: { dish, confidence: null, cuisine: null, ingredients: [] }
      }))
    } catch (err) {
      setState(s => ({ ...s, status: 'error', error: err.message ?? 'Something went wrong' }))
    }
  }, [])

  const fetchNutrition = useCallback(async (recipeId) => {
    try {
      return await getNutrition(recipeId)
    } catch {
      return null
    }
  }, [])

  const reset = useCallback(() => {
    setState({ status: 'idle', identified: null, recipes: [], error: null })
  }, [])

  return { ...state, identify, search, fetchNutrition, reset }
}
