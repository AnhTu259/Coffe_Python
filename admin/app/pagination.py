"""Đối tượng phân trang dựng từ thông tin 'pagination' backend trả về."""


class Pagination:
    """Dựng đối tượng phân trang từ thông tin 'pagination' backend trả về (dùng cho macro)."""
    def __init__(self, meta):
        meta = meta or {}
        self.page = meta.get("page", 1)
        self.pages = meta.get("pages", 0)
        self.per_page = meta.get("per_page", 10)
        self.total = meta.get("total", 0)
        self.has_prev = meta.get("has_prev", False)
        self.has_next = meta.get("has_next", False)
        self.prev_num = self.page - 1 if self.has_prev else None
        self.next_num = self.page + 1 if self.has_next else None

    def iter_pages(self, left_edge=1, left_current=2, right_current=3, right_edge=1):
        last = 0
        for num in range(1, self.pages + 1):
            if (num <= left_edge or self.page - left_current - 1 < num < self.page + right_current
                    or num > self.pages - right_edge):
                if last + 1 != num:
                    yield None
                yield num
                last = num
