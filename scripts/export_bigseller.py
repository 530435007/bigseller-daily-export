import argparse
from datetime import datetime
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def download(page, out, prefix):
    item = page.get_by_text('下载', exact=True).last
    with page.expect_download(timeout=90000) as event:
        item.click(timeout=90000)
    file = event.value
    if not (file.suggested_filename.startswith(prefix) and file.suggested_filename.endswith('.xlsx')):
        raise ValueError('导出文件类型不符')
    path = out / Path(file.suggested_filename).name
    file.save_as(path)
    page.get_by_role('button', name=re.compile(r'^关\s*闭$')).last.click(timeout=10000)
    page.evaluate('window.scrollTo(0, 0)')
    return path


def dismiss_region_notice(page):
    title = page.get_by_text('温馨提示', exact=True)
    region_link = page.get_by_text('www.bigseller.pro', exact=True)
    dismiss = page.get_by_role('button', name='暂不提示', exact=True)
    if not title.is_visible() or not region_link.is_visible() or not dismiss.is_visible():
        return False
    dismiss.click(timeout=5000)
    expect(dismiss).to_be_hidden(timeout=5000)
    return True


def open_inventory_export(page):
    menu = page.get_by_text('导入&导出', exact=True).last
    all_pages = page.get_by_text('按全部页导出', exact=True).last
    dismiss_region_notice(page)
    try:
        menu.click(timeout=10000)
        all_pages.click(timeout=10000)
    except PlaywrightTimeoutError:
        if not dismiss_region_notice(page):
            raise
        if not all_pages.is_visible():
            menu.click(timeout=10000)
        all_pages.click(timeout=10000)


def export(out, profile, setup=False, browser_channel=None):
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(profile), channel=browser_channel, chromium_sandbox=True, headless=not setup, accept_downloads=True, viewport={'width': 1600, 'height': 1100})
        page = ctx.pages[0]
        step = '库存导出'
        try:
            page.goto('https://www.bigseller.com/web/inventory/index.htm', wait_until='domcontentloaded', timeout=50000)
            if setup and 'login' in page.url:
                page.wait_for_url('**/web/**', timeout=240000)
                page.goto('https://www.bigseller.com/web/inventory/index.htm', wait_until='domcontentloaded')
            if 'login' in page.url:
                raise ValueError('BigSeller 登录已失效，请登录后补跑')
            open_inventory_export(page)
            stock = download(page, out, '库存清单')
            step = '打开销量报告'
            page.get_by_text('数据', exact=True).first.hover(timeout=10000)
            sales_link = page.get_by_text('销量报告', exact=True).first
            href = sales_link.evaluate("e => e.closest('a')?.href || ''", timeout=8000)
            if href.startswith('https://www.bigseller.com/web/'):
                page.goto(href, wait_until='domcontentloaded', timeout=30000)
            else:
                sales_link.click(timeout=10000)
                page.wait_for_timeout(1000)
                page = ctx.pages[-1]
            page.get_by_text('按商品SKU汇总', exact=True).last.click(timeout=15000)
            page.get_by_text('过去30天', exact=True).last.click(timeout=15000)
            step = '确认商品 SKU 和组合子 SKU 口径'
            selection = page.locator('.ant-select-selection-selected-value')
            child = selection.filter(has_text=re.compile(r'^组合SKU按子SKU统计$'))
            independent = selection.filter(has_text=re.compile(r'^组合SKU独立统计$'))
            expect(child.or_(independent)).to_be_visible(timeout=12000)
            if independent.is_visible():
                independent.click(timeout=10000)
                page.get_by_text('组合SKU按子SKU统计', exact=True).last.click(timeout=10000)
            expect(child).to_be_visible(timeout=12000)
            step = '打开商品 SKU 导出菜单'
            page.mouse.move(20, 10)
            close_button = page.get_by_role('button', name=re.compile(r'^关\s*闭$')).last
            if any(title.is_visible() for title in page.get_by_text('下载BigSeller App', exact=True).all()) and close_button.is_visible():
                close_button.click(timeout=5000)
            page.locator('span.bsicon_download.table_action_column_iocn.ant-dropdown-trigger:visible').click(timeout=15000)
            page.get_by_text('按商品SKU导出', exact=True).last.click(timeout=10000)
            step = '下载销量文件'
            sales = download(page, out, '销量报告')
            return sales, stock
        except Exception as exc:
            raise ValueError('BigSeller 导出失败（' + step + '）：' + str(exc).splitlines()[0][:220]) from None
        finally:
            ctx.close()



def main():
    parser = argparse.ArgumentParser(description="下载 BigSeller 销量与库存 Excel")
    parser.add_argument("--setup", action="store_true", help="打开浏览器用于首次登录或恢复会话")
    parser.add_argument("--profile", type=Path, default=ROOT / ".bigseller-profile")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    parser.add_argument("--browser-channel", choices=["chrome", "msedge"])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    try:
        with TemporaryDirectory(prefix=".export-", dir=args.output) as staging:
            pending = Path(staging)
            sales, stock = export(pending, args.profile.resolve(), args.setup, args.browser_channel)
            for path in (sales, stock):
                with ZipFile(path) as workbook:
                    if "xl/workbook.xml" not in workbook.namelist():
                        raise ValueError(f"导出结果不是 Excel 工作簿：{path.name}")
            completed = args.output / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            pending.rename(completed)
            print(f"销量：{completed / sales.name}")
            print(f"库存：{completed / stock.name}")
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
