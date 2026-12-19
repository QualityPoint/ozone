import type { LocaleCode } from "@/types"

/**
 * A number with thousands separators and Latin digits, in both languages (as blinktech shows
 * figures), with at most `digits` decimals: 50000 → "50,000", 15.291 → "15.29" with 2.
 */
export function formatNumber(value: number, digits = 0): string {
	return new Intl.NumberFormat("en-US", {
		maximumFractionDigits: digits,
	}).format(value)
}

/**
 * Dates in the visitor's language: the Gregorian calendar in Arabic too (ar-SA would default to the
 * Hijri one), with Latin digits.
 */
const DATE_LOCALE: Record<LocaleCode, string> = {
	ar: "ar-SA-u-nu-latn-ca-gregory",
	en: "en-GB",
}

/** A month's short name, January being 0: "Jan", "يناير". */
export function formatMonth(month: number, code: LocaleCode): string {
	return new Intl.DateTimeFormat(DATE_LOCALE[code], { month: "short" }).format(
		new Date(2026, month, 1),
	)
}

/** A date in the visitor's language, from the server's "2026-11-01": "1 Nov 2026". */
export function formatDate(value: string, code: LocaleCode): string {
	return new Intl.DateTimeFormat(DATE_LOCALE[code], {
		dateStyle: "medium",
	}).format(new Date(`${value}T00:00:00`))
}

/** A date and time in the visitor's language, from the server's "2026-10-27 10:42:00": "27 Oct 2026, 10:42". */
export function formatDateTime(value: string, code: LocaleCode): string {
	return new Intl.DateTimeFormat(DATE_LOCALE[code], {
		dateStyle: "medium",
		timeStyle: "short",
	}).format(new Date(value.replace(" ", "T")))
}

/** An amount in its currency, with Latin digits in both languages: "3,900.00 SAR" / "3,900.00 ر.س.". */
export function formatMoney(
	value: number,
	currency: string,
	locale: string,
): string {
	return new Intl.NumberFormat(locale === "ar" ? "ar-SA-u-nu-latn" : "en-US", {
		style: "currency",
		currency,
		maximumFractionDigits: 2,
	}).format(value)
}

/**
 * An IBAN as ERPNext's Bank Account form shows it: in groups of four, "SA03 8000 0000 6080 1016 7519", save those
 * of Burundi, El Salvador, Egypt and Libya, shown as stored. Mirrors Frappe's frappe.utils.get_formatted_iban
 * (public/js/frappe/utils/utils.js, Frappe 16.65.0), which the portal can't load; ERPNext stores the IBAN without
 * spaces. CON-Q125, task CON-S031.
 */
export function formatIban(value: string): string {
	if (
		!value ||
		["BI", "SV", "EG", "LY"].some((country) => value.startsWith(country))
	) {
		return value
	}
	return value.replaceAll(" ", "").replace(/(.{4})(?=.)/g, "$1 ")
}

export type PluralForms = Record<
	"one" | "two" | "few" | "many" | "other",
	string
>

/**
 * A counted phrase from its plural forms (Intl.PluralRules): "one" and "two" are whole phrases
 * ("شهران", "twice"); the others follow the number, after `lead` when given ("كل 3 أيام", "every
 * 3 days").
 */
export function counted(
	count: number,
	forms: PluralForms,
	locale: string,
	lead = "",
): string {
	const form = new Intl.PluralRules(locale).select(count)
	if (form === "one" || form === "two") return forms[form]
	const phrase = `${formatNumber(count)} ${forms[form === "zero" ? "other" : form]}`
	return lead ? `${lead} ${phrase}` : phrase
}
