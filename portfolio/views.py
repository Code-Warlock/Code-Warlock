from django.contrib import messages
from django.db.models import F
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import get_template
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView
from xhtml2pdf import pisa

from .forms import CommentForm
from .models import (
    Award,
    BlogPost,
    ContactMessage,
    Education,
    Experience,
    Profile,
    Project,
    Skill,
)


def healthz(request):
    return HttpResponse('ok', content_type='text/plain')


def home(request):
    if request.method == 'POST':
        ContactMessage.objects.create(
            name=request.POST.get('name'),
            email=request.POST.get('email'),
            subject=request.POST.get('subject'),
            message=request.POST.get('message'),
        )
        messages.success(request, 'Message received! I will get back to you shortly.')
        return HttpResponseRedirect(reverse('home') + '#contact')

    context = {
        'profile': Profile.objects.first(),
        'skills': Skill.objects.all(),
        'projects': Project.objects.all(),
        'experiences': Experience.objects.all(),
        
        'posts': BlogPost.objects.defer('content').order_by('-published_date')[:3],
        'education': Education.objects.all(),
        'awards': Award.objects.all(),
    }
    return render(request, 'home.html', context)


def resume(request):
    profile = Profile.objects.first()
    context = {
        'profile': profile,
        'experiences': Experience.objects.all(),
        'education': Education.objects.all(),
        'skills': Skill.objects.all(),
        'awards': Award.objects.all(),
    }

    html = get_template('resume_pdf.html').render(context)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{profile.name}_Resume.pdf"'

    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('We had some errors <pre>' + html + '</pre>')
    return response


class BlogListView(ListView):
    model = BlogPost
    template_name = 'blog_list.html'
    context_object_name = 'posts'
    queryset = BlogPost.objects.defer('content').order_by('-published_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = Profile.objects.first()
        return context


class BlogDetailView(DetailView):
    model = BlogPost
    template_name = 'blog_detail.html'
    context_object_name = 'post'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)

        session_key = f'viewed_post_{obj.id}'
        if not self.request.session.get(session_key, False):
            
            BlogPost.objects.filter(pk=obj.pk).update(views=F('views') + 1)
            obj.views += 1
            self.request.session[session_key] = True
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = Profile.objects.first()
        context['form'] = CommentForm()
        context['has_liked'] = self.request.session.get(
            f'liked_post_{self.object.id}', False
        )
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = CommentForm(request.POST)

        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = self.object
            comment.save()
            return redirect('blog_detail', slug=self.object.slug)

        context = self.get_context_data(object=self.object)
        context['form'] = form
        return self.render_to_response(context)


@require_POST
def like_post(request, slug):
    
    post = get_object_or_404(BlogPost.objects.only('id', 'likes'), slug=slug)
    session_key = f'liked_post_{post.id}'

    if not request.session.get(session_key, False):
        BlogPost.objects.filter(pk=post.pk).update(likes=F('likes') + 1)
        request.session[session_key] = True
        liked = True
    else:
        BlogPost.objects.filter(pk=post.pk, likes__gt=0).update(likes=F('likes') - 1)
        request.session.pop(session_key, None)
        liked = False

    post.refresh_from_db(fields=['likes'])
    return JsonResponse({'liked': liked, 'count': post.likes})