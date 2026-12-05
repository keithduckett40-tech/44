# Proposal: Excel formula to add or subtract days from a date

**Find the job on Upwork:** search "Excel date calculation" (posted under Data Entry).

---

Hi, I already built this so you can see it working before you hire anyone. The workbook is attached (date-calculator.xlsx).

- **Calculator tab:** enter a start date and any number of days (negative to go back). Pick "Calendar days" or "Business days" from a dropdown. It returns the result date, the weekday, and the calendar and business days between them.
- **Batch tab:** paste up to 200 dates at once, each with its own number of days and Y/N for business days.
- **Holidays tab:** US 2026 holidays are filled in and skipped automatically for business days. Edit the list to match your company.

The core formulas, if you want to use them in your own sheet:
- Calendar days: `=A2+B2`
- Business days, skipping weekends and holidays: `=WORKDAY(A2,B2,Holidays!A2:A50)`

Tested: Dec 5, 2026 + 45 days = Jan 19, 2027. July 2, 2026 + 5 business days = July 10, 2026 (it skips July 3 and the weekend).

If your dates or rules are different (for example a Saturday work week), tell me and I'll adjust it the same day.

**Suggested bid:** fixed $25
