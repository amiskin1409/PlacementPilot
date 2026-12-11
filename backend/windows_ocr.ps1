# Read a bounded request from stdin so document contents never appear in process arguments.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null = [Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]

$extensions = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1
}
$operation = $extensions | Where-Object {
    $_.IsGenericMethod -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
$action = $extensions | Where-Object {
    !$_.IsGenericMethod -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'
} | Select-Object -First 1

function Get-AsyncResult($value, [Type]$resultType) {
    $task = $operation.MakeGenericMethod($resultType).Invoke($null, @($value))
    $task.Wait()
    return $task.Result
}

$request = [Console]::In.ReadToEnd() | ConvertFrom-Json
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (!$engine) { exit 2 }
$source = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
$writer = [Windows.Storage.Streams.DataWriter,Windows.Storage.Streams,ContentType=WindowsRuntime]::new($source)
$writer.WriteBytes([Convert]::FromBase64String($request.document))
$null = Get-AsyncResult $writer.StoreAsync() ([uint32])
$null = $writer.DetachStream()
$writer.Dispose()
$source.Seek(0)
$pdf = Get-AsyncResult ([Windows.Data.Pdf.PdfDocument]::LoadFromStreamAsync($source)) ([Windows.Data.Pdf.PdfDocument])
$texts = @()
foreach ($index in $request.pages) {
    $page = $pdf.GetPage([uint32]$index)
    $stream = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
    try {
        $options = [Windows.Data.Pdf.PdfPageRenderOptions,Windows.Data.Pdf,ContentType=WindowsRuntime]::new()
        $scale = 2000.0 / [Math]::Max($page.Size.Width, $page.Size.Height)
        $options.DestinationWidth = [uint32][Math]::Max(1, $page.Size.Width * $scale)
        $options.DestinationHeight = [uint32][Math]::Max(1, $page.Size.Height * $scale)
        $render = $action.Invoke($null, @($page.RenderToStreamAsync($stream, $options)))
        $render.Wait()
        $stream.Seek(0)
        $decoder = Get-AsyncResult ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Get-AsyncResult $decoder.GetSoftwareBitmapAsync() ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
        try {
            $recognized = Get-AsyncResult ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
            $texts += (($recognized.Lines | ForEach-Object { $_.Text }) -join [Environment]::NewLine)
        } finally { $bitmap.Dispose() }
    } finally {
        $stream.Dispose()
        $page.Dispose()
    }
}
$source.Dispose()
[Console]::Write((ConvertTo-Json -InputObject @($texts) -Compress))
