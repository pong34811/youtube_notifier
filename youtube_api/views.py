"""
YouTube API Key management views.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.decorators import method_decorator
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from .models import YouTubeAPIKey


class APIKeyListView(ListView):
    model = YouTubeAPIKey
    template_name = 'youtube_api/api_key_list.html'
    context_object_name = 'api_keys'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_keys'] = YouTubeAPIKey.objects.count()
        context['active_keys'] = YouTubeAPIKey.objects.filter(is_use=True).count()
        return context


class APIKeyCreateView(CreateView):
    model = YouTubeAPIKey
    fields = ['key', 'name', 'daily_quota']
    template_name = 'youtube_api/api_key_form.html'
    success_url = reverse_lazy('youtube_api:list')

    def form_valid(self, form):
        messages.success(self.request, 'API key added successfully.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Please fix the errors below.')
        return super().form_invalid(form)


class APIKeyUpdateView(UpdateView):
    model = YouTubeAPIKey
    fields = ['key', 'name', 'daily_quota', 'is_use']
    template_name = 'youtube_api/api_key_form.html'
    success_url = reverse_lazy('youtube_api:list')

    def form_valid(self, form):
        messages.success(self.request, 'API key updated successfully.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Please fix the errors below.')
        return super().form_invalid(form)


class APIKeyDeleteView(DeleteView):
    model = YouTubeAPIKey
    success_url = reverse_lazy('youtube_api:list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'API key deleted successfully.')
        return super().delete(request, *args, **kwargs)


def rotate_key_view(request, pk):
    """View to manually rotate (activate/deactivate) an API key."""
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to rotate API keys.")
        return redirect('youtube_api:list')

    api_key = get_object_or_404(YouTubeAPIKey, pk=pk)
    if api_key.is_use:
        api_key.rotate_out(reason="Manually rotated out via admin")
        messages.info(request, f"API key '{api_key}' has been deactivated.")
    else:
        api_key.rotate_in()
        messages.success(request, f"API key '{api_key}' has been activated.")
    return redirect('youtube_api:list')
