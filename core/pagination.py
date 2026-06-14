from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """Standard pagination with configurable page size."""

    page_size = 25
    page_size_query_param = 'page_size'
    max_page_size = 200


class LargePagination(PageNumberPagination):
    """Pagination for export endpoints allowing larger page sizes."""

    page_size = 100
    page_size_query_param = 'page_size'
    max_page_size = 1000
