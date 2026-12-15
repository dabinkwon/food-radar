from django.urls import path

from . import views


app_name = 'ingredients'

urlpatterns = [
    path('markets/', views.MarketListView.as_view(), name='market-list'),
    path('ingredients/', views.IngredientListView.as_view(), name='ingredient-list'),
    path('ingredients/<int:pk>/', views.IngredientDetailView.as_view(), name='ingredient-detail'),
    path('ingredients/<int:pk>/prices/', views.IngredientPricesView.as_view(), name='ingredient-prices'),
    path('ingredients/<int:pk>/prices/history/', views.IngredientPriceHistoryView.as_view(), name='ingredient-price-history'),
    path('ingredients/<int:pk>/trends/', views.IngredientTrendsView.as_view(), name='ingredient-trends'),
    path('prices/summary/', views.PriceSummaryView.as_view(), name='price-summary'),
]
