from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('healthz/', views.healthz, name='healthz'),
    path('healthz', views.healthz),
    path('resume/', views.resume, name='resume'),
    path('blog/', views.BlogListView.as_view(), name='blog_list'),
    path('blog/like/<slug:slug>/', views.like_post, name='like_post'),
    path('blog/<slug:slug>/', views.BlogDetailView.as_view(), name='blog_detail'),
]