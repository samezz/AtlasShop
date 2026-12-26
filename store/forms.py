from django import forms

from .models import ProductReview


class ProductReviewForm(forms.Form):
    rating = forms.TypedChoiceField(
        choices=ProductReview.RATING_CHOICES,
        coerce=int,
        widget=forms.RadioSelect(attrs={'class': 'sr-only'}),
    )
    comment = forms.CharField(
        label='Your review (optional)',
        max_length=ProductReview.COMMENT_MAX_LENGTH,
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
    )
