import { api, get, patch, post, tokenHeaders } from './client'

export const getPosts = (params, signal) => get('posts/', { params, signal })
export const getPost = (id, signal) => get(`posts/${id}/`, { signal })

export const createPost = (body, token) => post('posts/', body, { token })
export const updatePost = (id, body, token) => patch(`posts/${id}/`, body, { token })
export const updateComment = (postId, commentId, content, token) => patch(`posts/${postId}/comments/${commentId}/`, { content }, { token })
export const createComment = (postId, content, token) => post(`posts/${postId}/comments/`, { content }, { token })

export async function deletePost(id, token) {
  await api.delete(`posts/${id}/`, { headers: tokenHeaders(token) })
}

export async function deleteComment(postId, commentId, token) {
  await api.delete(`posts/${postId}/comments/${commentId}/`, { headers: tokenHeaders(token) })
}
